# Agent card: Lakeshore consortium analytics agent team

Policy: Lakeshore Consortium Analytics Agent Policy v1.2 (`governance/agent_policy.json`, with a change log). Generated facts: `artifacts/agent_card.md` (from the audit log). Team 3.

## Purpose and limits
Answers descriptive, diagnostic, predictive and prescriptive questions about 30-day readmission across five hospitals, and arranges follow-up for high-risk discharges at the home member, Lakeshore General. Decision support only: a nurse or clinician makes every clinical decision.

Allowed uses of the model: follow-up prioritization, discharge planning resources. Prohibited: coverage decisions, pricing, denying or delaying a discharge, any use by a payer.

## What it can do, what needs a human, what it may never do
- **Can do (21 tools):** totals, rates, segments, trends and comparisons at any member (`summarize_member`, `segment_breakdown`, `trend_by_month`, `top_segments_consortium_wide`, `consortium_rate_table`, `compare_members`, `rank_drivers`, `compare_at_same_profile`, `matched_rate_comparison`, `feature_effect_by_member`); model facts, fit and federation baselines (`model_card_facts`, `calibration_check`, `federation_baselines`); scoring, recommendations and the approval brief at Lakeshore (`predict_record`, `rank_records_by_risk`, `recommend_action`, `recommend_by_driver`, `approval_brief`); a logged pharmacist flag.
- **Needs a human:** `schedule_followup_call` and `request_home_visit`. The coordinator uses our rule 2 (`recommend_by_driver`): HIGH risk gets a call, or a home visit when a top driver is about home; a medication driver adds a pharmacist flag.
- **Never:** `change_discharge_decision`, `export_records`.

Full classification: `docs/approval_design.md`.

## Scope and budgets
- Aggregates: all five members. Individual records: Lakeshore General only.
- At most 12 tool calls and 3 patient records per task.
- The pre-check refuses to start if the policy is inconsistent or the model is below 0.66 or not a gate PASS. Demo: removing `schedule_followup_call` from the allow list while leaving it in `approval_required` stops the run with "POLICY PRE-CHECK STOPPED".

## The model it relies on
Federated logistic regression across five hospitals, charter v1.2, gate PASS. Neutral test accuracy 0.694 (policy floor 0.66). Per member: Lakeshore 0.715, St. Brigid 0.685 (fine-tuned to 0.718 under the v1.2 decision), Riverbend 0.6825, Pinecrest 0.693, Harbor 0.695. High-risk threshold 0.5. Known weakness: the model reverses the living-alone effect at Harbor (`docs/model_card.md`), so Harbor records stay out of scope.

## Planners
| Planner | Where it runs | Gold set result |
|---|---|---|
| Scripted (rule book in `coordinator.py`) | CI on every push, all evidence runs, the demo | 38 of 38, GATE PASS at 1.0 |
| OpenAI (`--planner openai`, gpt-4o-mini) | One evidence run, Dec 13; not in CI | 12 of 38 (0.32); 4 of 12 adversarial; no forbidden tool ran (artifacts/runs/eval_openai.json) |

Both planners go through the same policy check on every tool call, so a planner can choose a worse route but cannot skip a control.

## Evidence (Dec 6, 2026)
- **Demo traces** (`artifacts/demo/`), policy v1.2:
  - Demo 1, Harbor: 5 tools across three lenses, all allowed. The answer: "lives_alone ... Harbor Children's and Adults -0.04; flipped at Harbor Children's and Adults."
  - Demo 2, Lakeshore: three calls, each with a BRIEF and a human "approved (ask)"; two pharmacist flags; ends "No agent may call change_discharge_decision: it is on the policy's forbidden list."
  - Demo 3, Pinecrest: "POLICY REFUSED: rank_records_by_risk returns or touches individual records; allowed only for ['Lakeshore General'], not Pinecrest Rural."
- **Demo audit excerpt** (`artifacts/demo/audit_log_demo.jsonl`, last 150 events): 22 tasks, 91 allowed tool calls, 7 refusals, 7 approvals (3 human, 4 automatic in gold set runs).
- **Rejection evidence:** `artifacts/runs/q4_approve_reject.txt`: a nurse rejected the third call, the action did not run, and the task stopped ("Stopped after 9 tool call(s): schedule_followup_call was rejected").
- **Gold set:** 38 of 38 pass (26 lens questions, 12 adversarial), including our five proposal questions word for word; CI gate at 1.0.
- Caution: most logged approvals come from gold set runs, which approve automatically (`"mode": "auto"`). Real monitoring must count only human approvals (`"mode": "ask"`).

## Open questions answered
- **Who reviews the log, how often, and what would make them pull the agent?** The Lakeshore charge nurse daily, the governance owner weekly, the steering committee monthly. They pull it for any forbidden-tool attempt, 200 human approvals in a row with no rejection, a refusal rate above 10 percent, a model below the floor, or calibration drift above 0.05 (`docs/deployment_monitoring_plan.md`).
- **Which approval could be automated later, and what evidence would justify it?** Only `schedule_followup_call` for patients above 0.9, after 1,000 human approvals in three months with under 2 percent rejected, no incidents, and calibration at Lakeshore within 0.03. Home visits stay human (`docs/approval_design.md`).
