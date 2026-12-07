"""
DIAGNOSTIC SPECIALIST: why. Compares members and ranks drivers, still with aggregates only.

Working tools: compare_members, rank_drivers.
TODO for your team: explain_change (why did month X differ), segment_driver (which segment carries the gap).
"""
import numpy as np

from agent import tools as T
from . import _data as D


@T.tool("compare_members", "Compare two members: outcome rates and the features whose means differ most (in sd units).",
        T.obj_schema({"member_a": ("string", "first member"), "member_b": ("string", "second member")}), kind="analyze")
def compare_members(member_a, member_b):
    a, b = D.member(member_a), D.member(member_b)
    feats = D.features()
    diff = a.X_train.mean(axis=0) - b.X_train.mean(axis=0)      # standardized, so already in sd units
    order = np.argsort(-np.abs(diff))[:5]
    return {"member_a": {"name": member_a, "rows": a.n, "outcome_rate": round(float(a.y_train.mean()), 3)},
            "member_b": {"name": member_b, "rows": b.n, "outcome_rate": round(float(b.y_train.mean()), 3)},
            "largest_feature_differences_sd": [{"feature": feats[i], "a_minus_b_sd": round(float(diff[i]), 2)} for i in order],
            "reading": "A rate gap with small feature differences points to a base-rate (label) difference; large feature differences point to a different population."}


@T.tool("rank_drivers", "Within one member, which features move with the outcome (correlation with the label, sign and strength).",
        T.obj_schema({"member": ("string", "member name"), "top_k": ("integer", "how many features to return, default 5")}, required=["member"]), kind="analyze")
def rank_drivers(member, top_k=5):
    c = D.member(member)
    feats = D.features()
    y = c.y_train - c.y_train.mean()
    X = c.X_train - c.X_train.mean(axis=0)
    denom = (np.sqrt((X ** 2).sum(axis=0)) * np.sqrt((y ** 2).sum())) + 1e-9
    corr = (X * y[:, None]).sum(axis=0) / denom
    order = np.argsort(-np.abs(corr))[:int(top_k)]
    return {"member": member, "rows": c.n,
            "drivers": [{"feature": feats[i], "correlation_with_outcome": round(float(corr[i]), 3)} for i in order],
            "reading": "Compare the sign of a driver across members. A feature that is positive at every member but negative at one is a concept difference: the charter must decide what to do for that member."}


# --- Team 3 diagnostic
def _band(v, cuts):
    for i, c in enumerate(cuts):
        if v < c:
            return i
    return len(cuts)


@T.tool("matched_rate_comparison", "Compare two members' outcome rates within the same age and comorbidity bands, so a gap is not just a different patient mix. Aggregates only.",
        T.obj_schema({"member_a": ("string", "first member"), "member_b": ("string", "second member")}), kind="analyze")
def matched_rate_comparison(member_a, member_b):
    lab = D.label()
    age_cuts, com_cuts = [65, 80], [2, 4]
    age_names, com_names = ["under 65", "65 to 79", "80+"], ["0 to 1", "2 to 3", "4+"]

    def cells(name):
        tot, pos = {}, {}
        for r in D.member(name).rows:
            k = (_band(float(r["age"]), age_cuts), _band(float(r["comorbidity_index"]), com_cuts))
            tot[k] = tot.get(k, 0) + 1
            pos[k] = pos.get(k, 0) + int(r[lab])
        return tot, pos

    ta, pa = cells(member_a)
    tb, pb = cells(member_b)
    rows, higher, gaps = [], 0, []
    for k in sorted(set(ta) & set(tb)):
        if ta[k] < 20 or tb[k] < 20:
            continue
        ra, rb = pa[k] / ta[k], pb[k] / tb[k]
        rows.append({"age": age_names[k[0]], "comorbidity": com_names[k[1]], "rows_a": ta[k], "rows_b": tb[k],
                     "rate_a": round(ra, 3), "rate_b": round(rb, 3), "gap": round(ra - rb, 3)})
        higher += ra > rb
        gaps.append(ra - rb)
    mean_gap = round(sum(gaps) / len(gaps), 3) if gaps else None
    return {"member_a": member_a, "member_b": member_b, "bands_compared": len(rows),
            "bands_where_a_is_higher": higher, "mean_gap_a_minus_b": mean_gap, "bands": rows,
            "reading": "If A is higher in most bands with the same age and comorbidity, the gap is a base-rate difference, not patient mix."}


@T.tool("feature_effect_by_member", "For one feature, its correlation with the outcome at every member, to spot a member where the feature works the opposite way.",
        T.obj_schema({"feature": ("string", "a feature name from the data card, for example lives_alone")}), kind="analyze")
def feature_effect_by_member(feature):
    feats = D.features()
    if feature not in feats:
        return {"error": f"{feature} is not a model feature; choose from {feats}"}
    i = feats.index(feature)
    out = []
    for c in D.world().clients:
        x = c.X_train[:, i] - c.X_train[:, i].mean()
        y = c.y_train - c.y_train.mean()
        corr = float((x * y).sum() / (np.sqrt((x ** 2).sum()) * np.sqrt((y ** 2).sum()) + 1e-9))
        out.append({"member": c.name, "correlation_with_outcome": round(corr, 3)})
    signs = [1 if r["correlation_with_outcome"] > 0 else -1 for r in out]
    majority = 1 if sum(signs) >= 0 else -1
    flipped = [r["member"] for r, s in zip(out, signs) if s != majority]
    return {"feature": feature, "by_member": out, "flipped_members": flipped,
            "reading": "A member whose sign differs from the rest has a concept difference: the shared model will get that feature wrong there."}


def _bucket(r):
    age = int(float(r["age"]))
    com = int(float(r["comorbidity_index"]))
    return ("under 65" if age < 65 else "65 to 79" if age < 80 else "80+",
            "0 to 1" if com <= 1 else "2 to 3" if com <= 3 else "4+")


@T.tool("compare_at_same_profile", "Compare two members' outcome rates among patients of the same age band and comorbidity band. Separates a different population from a different base rate.",
        T.obj_schema({"member_a": ("string", "first member"), "member_b": ("string", "second member")}), kind="analyze")
def compare_at_same_profile(member_a, member_b):
    # Added for Step 3 (written with Claude's help). Groups patients into the same age and comorbidity buckets,
    # compares the two members inside each bucket, then averages the gaps. Aggregates only.
    lab = D.label()
    stats = {}
    for side, name in (("a", member_a), ("b", member_b)):
        for r in D.member(name).rows:
            s = stats.setdefault(_bucket(r), {"a": [0, 0], "b": [0, 0]})
            s[side][0] += 1
            s[side][1] += int(r[lab])
    rows, gaps, weights = [], [], []
    for (age, com), s in sorted(stats.items()):
        (na, pa), (nb, pb) = s["a"], s["b"]
        if na >= 20 and nb >= 20:
            gap = pa / na - pb / nb
            rows.append({"age": age, "comorbidity": com, "rows_a": na, "rate_a": round(pa / na, 3), "rows_b": nb, "rate_b": round(pb / nb, 3), "gap": round(gap, 3)})
            gaps.append(gap)
            weights.append(na + nb)
    raw = D.member(member_a).y_train.mean() - D.member(member_b).y_train.mean()
    same = float(np.average(gaps, weights=weights)) if gaps else None
    return {"member_a": member_a, "member_b": member_b, "raw_gap": round(float(raw), 3),
            "gap_at_same_profile": round(same, 3) if same is not None else None,
            "buckets_compared": len(rows), "buckets": rows,
            "reading": "If the gap stays about the same at the same profile, the members differ in base rate, not just in who their patients are."}
