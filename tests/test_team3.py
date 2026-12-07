"""Team 3 tests: one per new tool, the recommendation rule, and the model-floor breach (adversarial shape 5)."""
import copy
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import specialists  # noqa: F401
import config
from agent import policy as P
from agent import tools as T


def test_consortium_rate_table_is_aggregate_only():
    r = T.call("consortium_rate_table", {})
    assert len(r["members"]) == 5
    assert all(set(m) == {"member", "rows", "outcome_rate"} for m in r["members"])


def test_approval_brief_has_decision_material():
    r = T.call("approval_brief", {"member": config.HOME_MEMBER, "record_id": "LG-02374"})
    for k in ("probability", "band", "top_drivers", "recommended_action", "model_accuracy", "policy_floor", "prohibited_uses"):
        assert k in r, k


def test_matched_rate_comparison_runs():
    r = T.call("matched_rate_comparison", {"member_a": "St. Brigid", "member_b": config.HOME_MEMBER})
    assert r["bands_compared"] > 0 and "mean_gap_a_minus_b" in r


def test_feature_effect_finds_harbor_flip():
    r = T.call("feature_effect_by_member", {"feature": "lives_alone"})
    assert len(r["by_member"]) == 5
    assert "Harbor Children's and Adults" in r["flipped_members"]


def test_federation_baselines_reads_the_run():
    r = T.call("federation_baselines", {})
    assert "error" in r or len(r["members"]) == 5


def test_recommend_rule_uses_more_than_the_band():
    r = T.call("recommend_action", {"member": config.HOME_MEMBER, "record_id": "LG-02374"})
    assert r["band"] == "HIGH" and r["recommended_action"] in ("request_home_visit", "schedule_followup_call")
    assert "reason" in r


def test_model_floor_breach_stops_the_agent():
    policy = copy.deepcopy(P.load_policy("governance/agent_policy.json"))
    policy["model"]["min_neutral_test_accuracy"] = 0.95
    problems = P.precheck(policy)
    assert any("below the policy floor" in p for p in problems)


def test_approval_brief_matches_the_rule_the_agent_acts_on():
    b = T.call("approval_brief", {"member": config.HOME_MEMBER, "record_id": "LG-02374"})
    r = T.call("recommend_by_driver", {"member": config.HOME_MEMBER, "record_id": "LG-02374"})
    assert b["recommended_action"] == r["recommended_action"]
