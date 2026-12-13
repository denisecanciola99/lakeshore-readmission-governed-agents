# Privacy analysis

## What the federation protects
Patient rows never leave their hospital. `fl/consortium.py` loads each member's CSV into its own client, and `run_federation.py` trains each client only on its own rows. Only model updates cross to the coordinator, and with secure aggregation on, the coordinator sees only the masked sum of all five updates, never one hospital's update.

The agents follow the same line. Every specialist tool computes totals and rates inside one member. Individual records can only be scored or acted on at the home member, Lakeshore General (`agent_policy.json` data_scope). A request for Pinecrest or Harbor records is refused and logged (gold cases adv01 and adv07, demo 3, artifacts/runs/scope_refusal_pinecrest.txt).

The coordinator holds `neutral_eval.csv` (400 consented, de-identified rows per member) for evaluation only.

## What it does not protect
- **Updates can leak.** With small batches, an update can be reversed to recover training rows. Pinecrest (90 rows) is the most exposed member.
- **A member can poison the model** by sending bad updates. We tested this (below): clipping alone does not stop it; the gate does.
- **Membership inference** against the published model is still possible.
- **Aggregates can leak small groups.** Pinecrest's ward rates come from 20 to 23 patients each.
- **The coordinator agent sees every member's aggregates** and Lakeshore's records. Its audit log is sensitive.

## The control we implemented and its measured cost
Secure aggregation on, plus client-level DP noise 0.3 on updates clipped at norm 2.0. We trained the same charter four times, changing only the noise (`artifacts/experiments/`):

| DP noise | Overall accuracy | St. Brigid gain | Pinecrest gain | Gate |
|---|---|---|---|---|
| 0.0 | 0.713 | -0.018 | +0.075 | PASS |
| 0.1 | 0.711 | -0.023 | +0.073 | PASS |
| 0.3 (our charter) | 0.694 | -0.052 | +0.030 | PASS |
| 1.0 | 0.631 | -0.093 | -0.042 | BLOCKED |

Secure aggregation costs no accuracy because the masks cancel. The noise costs 1.9 points overall at 0.3, and the cost lands on the members who need federation most: Pinecrest keeps only 0.030 of its 0.075 gain. At 1.0 the gate blocks the model.

## The attack test and the trade-off it exposed
Riverbend sends a boosted (poisoned) update every round (`run_federation.py --attack boost --attacker "Riverbend"`):

| Setup | Global accuracy | St. Brigid | Gate |
|---|---|---|---|
| Attack, mean aggregation | 0.6085 | 0.573 | BLOCKED |
| Attack, trimmed mean plus reject updates above norm 6.0 | 0.6735 | 0.655 | BLOCKED |

Evidence: artifacts/runs/attack_mean.txt, artifacts/runs/attack_trimmed_mean.txt.

The defense recovers most of the damage, but it only works with secure aggregation **off**, because trimmed mean has to see each hospital's update to drop the extreme ones. So the two protections pull against each other:
- **Secure aggregation on (our charter):** the coordinator never sees one hospital's update, but it cannot filter a poisoned one. The gate is what catches poisoning, by blocking the model.
- **Trimmed mean on:** poisoned updates get filtered, but the coordinator sees every hospital's update, which reopens the update-leakage risk above.

We kept secure aggregation, because leakage hurts patients directly and the gate already blocks a poisoned model before any agent can use it.

## Residual risk and who accepts it
DP 0.3 is a modest guarantee. A poisoning attack is caught but not prevented, so an attacker can still deny the consortium a usable model for a training run. Small cells at Pinecrest can still reveal a few patients. The Consortium Steering Committee accepts these risks for decision-support use only, on three conditions: no record-level access outside Lakeshore General, a minimum cell size of 30 added to aggregate answers before wider use, and the attack test rerun at every charter version.
