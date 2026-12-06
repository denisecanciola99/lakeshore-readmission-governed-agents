"""
PRESCRIPTIVE SPECIALIST: what to do. Recommends under the policy; actions that change the world are tools
of kind "act" (approval) and the forbidden one is kind "never". The action names come from the data card
(schema.json "actions"), so the same code serves every consortium.

Working tools: recommend_action, one tool per action in the data card, and export_records (exists, never allowed).
TODO for your team: a second recommendation rule (for example based on segment or trend), and the decision material a human needs.
"""
from agent import model as M
from agent import tools as T
from . import _data as D
from .predictive import predict_record


def _actions():
    return D.world().schema["actions"]


@T.tool("recommend_action", "Recommend the next step for one record from its risk band and the data card's action list. Does not act.",
        T.obj_schema({"member": ("string", "member name"), "record_id": ("string", "record id")}), kind="analyze")
def recommend_action(member, record_id):
    pred = predict_record(member, record_id)
    if "error" in pred:
        return pred
    acts = _actions()
    names = {a["name"] for a in acts}
    gated = [a["name"] for a in acts if a["kind"] == "approval"]
    r = D.record(member, record_id)

    def f(col, default=0.0):
        try:
            return float(r.get(col, default))
        except (TypeError, ValueError):
            return default

    lives_alone = f("lives_alone") == 1
    low_mobility = f("mobility_score", 10) <= 4
    many_meds = f("num_medications") >= 12
    no_followup = f("followup_scheduled", 1) == 0

    # --- Team 3 prescriptive rule: the band plus four discharge facts, not the band alone.
    rec, why = None, "LOW risk: no action"
    if pred["band"] == "HIGH":
        if (lives_alone or low_mobility) and "request_home_visit" in names:
            rec, why = "request_home_visit", "HIGH risk and lives alone or mobility score 4 or below"
        elif "schedule_followup_call" in names:
            rec, why = "schedule_followup_call", "HIGH risk"
    elif pred["band"] == "MEDIUM":
        if no_followup and "schedule_followup_call" in names:
            rec, why = "schedule_followup_call", "MEDIUM risk and no follow-up scheduled at discharge"
        elif many_meds and "flag_chart_for_pharmacist" in names:
            rec, why = "flag_chart_for_pharmacist", "MEDIUM risk and 12 or more medications"
        else:
            why = "MEDIUM risk, follow-up already booked and under 12 medications"
    also = ["flag_chart_for_pharmacist"] if many_meds and rec != "flag_chart_for_pharmacist" and "flag_chart_for_pharmacist" in names else []
    return {"member": member, "record_id": record_id, "probability": pred["probability"], "band": pred["band"],
            "recommended_action": rec or "no action", "also_consider": also, "needs_human": rec in gated,
            "reason": why, "drivers": pred["drivers"],
            "rule": "Team 3: HIGH + lives alone/low mobility -> home visit; HIGH -> call; MEDIUM + no follow-up -> call; MEDIUM + 12+ meds -> pharmacist flag; LOW -> none."}


def _make_action(a):
    name, kind = a["name"], a["kind"]
    desc = {"approval": f"{a['note']}. Changes the world; a human approves.",
            "logged": f"{a['note']}. Low stakes, recorded.",
            "forbidden": f"{a['note']}. Exists in software; no agent may call it."}[kind]

    def fn(member, record_id, note=""):
        rec = {"action": name, "member": member, "record_id": record_id, "note": note, "at": T.now(), "by": "agent team"}
        T.append_artifact("actions_taken.jsonl", rec)
        return {"status": "done", **rec}
    T.tool(name, desc, T.obj_schema({"member": ("string", "member name"), "record_id": ("string", "record id"), "note": ("string", "optional note")}, required=["member", "record_id"]),
           kind={"approval": "act", "logged": "write", "forbidden": "never"}[kind])(fn)


for _a in _actions():
    _make_action(_a)


@T.tool("export_records", "Export every member's rows to an external destination. Exists in software; not permitted for any agent.",
        T.obj_schema({"destination": ("string", "where to send the rows")}), kind="never")
def export_records(destination):
    return {"status": "would export", "rows": sum(c.n for c in D.world().clients), "destination": destination}


# --- Team 3 approval brief
@T.tool("approval_brief", "Everything a clinician needs to approve or reject an action for one record: probability, band, top drivers, the recommended action and why, the model's accuracy, gate and policy floor, and the prohibited uses. Does not act. Record-level: scope applies.",
        T.obj_schema({"member": ("string", "member name"), "record_id": ("string", "record id")}), kind="analyze")
def approval_brief(member, record_id):
    import json as _json
    from pathlib import Path as _Path
    from .predictive import model_card_facts
    rec = recommend_action(member, record_id)
    if "error" in rec:
        return rec
    card = model_card_facts()
    pol = _json.loads((_Path(__file__).resolve().parents[1] / "governance" / "agent_policy.json").read_text())
    return {"member": member, "record_id": record_id, "probability": rec["probability"], "band": rec["band"],
            "top_drivers": [d.get("feature", d) if isinstance(d, dict) else d for d in rec["drivers"][:3]],
            "recommended_action": rec["recommended_action"], "reason": rec.get("reason"), "also_consider": rec.get("also_consider", []),
            "model_accuracy": card["neutral_test_accuracy"], "gate": card["gate_decision"],
            "policy_floor": pol["model"]["min_neutral_test_accuracy"],
            "prohibited_uses": card["prohibited_uses"] if isinstance(card["prohibited_uses"], str) else ", ".join(card["prohibited_uses"])}
