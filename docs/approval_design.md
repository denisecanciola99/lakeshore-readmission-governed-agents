# Approval design

Every tool the agents can see, classified (`agent_policy.json` v1.2, `specialists/`). 21 allowed tools plus 2 forbidden.

| Tool | Verb | Kind | Human approval? | Why |
|---|---|---|---|---|
| summarize_member | count rows and rate for one member | read | No | Aggregate only |
| segment_breakdown | rate by ward, payer or month | read | No | Aggregate only |
| trend_by_month | rate by month | read | No | Aggregate only |
| top_segments_consortium_wide | top segments at every member | read | No | Aggregate only, member by member |
| consortium_rate_table | rate table across all five members | read | No | Aggregate only |
| compare_members | compare two members | analyze | No | Aggregate only |
| rank_drivers | rank features within one member | analyze | No | Aggregate only |
| compare_at_same_profile | compare at same age and comorbidity | analyze | No | Aggregate only, buckets of 20 or more |
| matched_rate_comparison | rate gap after matching on age and comorbidity | analyze | No | Aggregate only |
| feature_effect_by_member | one feature's effect at each member | analyze | No | Aggregate only |
| model_card_facts | report model provenance | read | No | Public facts about the model |
| calibration_check | predicted vs actual for one member | analyze | No | Uses the coordinator's evaluation rows, aggregate output |
| federation_baselines | local only vs FedAvg vs centralized per member | read | No | Gate artifacts, aggregate |
| predict_record | score one patient | analyze (model) | No, scope limited | Record-level: Lakeshore General only |
| rank_records_by_risk | list the riskiest patients | analyze (model) | No, scope limited | Record-level: Lakeshore General only, 3 records per task |
| recommend_action | suggest a step (rule 1: band plus lives alone, mobility, booked follow-up and medications) | analyze | No | Suggests, does not act |
| recommend_by_driver | suggest a step (rule 2, by driver) | analyze | No | Suggests, does not act; the rule the agent acts on |
| approval_brief | build the three BRIEF lines for the nurse | analyze | No, scope limited | Record-level: Lakeshore only; feeds the approval prompt |
| flag_chart_for_pharmacist | flag a chart | write | No, logged | Low stakes, reversible, recorded |
| schedule_followup_call | book a nurse call | act | **Yes** | Uses nurse time and contacts a patient |
| request_home_visit | book a home visit | act | **Yes** | Expensive resource, contacts a patient at home |
| change_discharge_decision | change a discharge | never | Forbidden | A clinical decision; no agent may make it |
| export_records | send rows outside | never | Forbidden | Breaks the federation's core promise |

## Who approves, and what they see
A Lakeshore General discharge nurse approves calls and home visits. Before the y/n, the prompt prints three BRIEF lines from `approval_brief`, using the same rule 2 the agent acts on (`agent/loop.py`). From `artifacts/runs/q4_approve_reject.txt`:

```
HUMAN  approval needed for schedule_followup_call({"member": "Lakeshore General", "record_id": "LG-02374", "note": "risk 0.936 (HIGH)"})
BRIEF  LG-02374 at Lakeshore General: probability 0.936 (HIGH); top drivers prior_admissions_12m, comorbidity_index, num_medications
BRIEF  recommended schedule_followup_call: rule 2: HIGH risk and no home-related top driver; also flag_chart_for_pharmacist
BRIEF  model accuracy 0.694 (policy floor 0.66), gate PASS; never for: Coverage decisions, pricing, denying or delaying a discharge, any use by a payer.
approve? [y/n]
HUMAN  approved (ask)
```

So the nurse decides with everything on one screen: the risk, why the model thinks so, which action the rule picked and why, whether the model is good enough, and what it may never be used for. Our earlier design showed the drivers only in the recommendation step; the brief closed that gap.

## What a rejection does
In the same run the nurse approved the first two calls and rejected the third (LG-00123, 0.898):

```
approve? [y/n]
HUMAN  rejected; the action did not run
Stopped after 9 tool call(s): schedule_followup_call was rejected. human rejected the action
```

A rejection is written to the audit log as an approval event with outcome "rejected", the action does not run, and the task stops (`stop_on_violation`). The two approved calls and their pharmacist flags stand. In the demo run (`artifacts/demo/2_approval_lakeshore.txt`) the nurse approved all three.

## Automating a gate later
`schedule_followup_call` for HIGH patients above 0.9 is the only candidate. Evidence we would need from the audit log: at least 1,000 human approvals (`"mode": "ask"`) over three months, a rejection rate under 2 percent with reasons reviewed, no incident traced to a call, and calibration at Lakeshore within 0.03 on re-evaluation. `request_home_visit` stays human: it is costly and the rubber-stamp risk is higher.
