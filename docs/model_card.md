# Model card: Lakeshore Readmission Consortium, federated readmitted_30d model

Generated details (run id, policy hash, round by round log) are in artifacts/federated_model_card.md, written by run_federation.py. This card adds what the generator cannot know.

## Intended use and prohibited uses
Intended: help nurses prioritize follow-up calls and discharge planning resources.
Prohibited: coverage decisions, pricing, denying or delaying a discharge, any use by a payer.

## Members and data
| Member | Rows | Base rate | How this member differs (our finding) |
|---|---|---|---|
| Lakeshore General | 2,600 | 0.36 | Largest member. The only member whose individual records the agents may score (agent policy scope). |
| St. Brigid | 1,400 | 0.41 | Higher readmission at the same features: 0.054 above Lakeshore at the same age and comorbidity, higher in 9 of 9 bands (artifacts/runs/q2_diagnostic.txt). Federation costs it the most accuracy. |
| Riverbend | 900 | 0.48 | Highest base rate. Lowest FedAvg accuracy (0.6825), so it is the member a stricter floor would block. |
| Pinecrest Rural | 90 | 0.29 | Too small to train alone. Gains the most from federation. |
| Harbor Children's and Adults | 700 | 0.39 | Living alone LOWERS risk here (visiting nurse program). Correlation -0.04 vs +0.04 to +0.27 at the other four. |

Provenance: instructor-generated synthetic data, data/consortia/hospitals, standardized with the schema.json reference statistics.

## Training (charter v1.2)
15 rounds, up to 5 local epochs, mean aggregation, update clipping at 2.0, secure aggregation on, differential privacy noise 0.3. Gate: global accuracy at least 0.68, every member at least 0.66, gap between members at most 0.12, and no member may lose more than 0.03 against training alone without a recorded fine-tuning decision.

### How the charter got here
| Version | Change | Why (evidence) |
|---|---|---|
| 1.0 | Starting charter, member floor 0.62 | Template values adjusted to our consortium |
| 1.1 | Member floor 0.62 to 0.66 | Floor test: at 0.69 the gate BLOCKS on Riverbend (0.6825). 0.66 clears every member and matches the agent policy's model floor (artifacts/runs/floor_test_0.69.txt) |
| 1.2 | Added `max_member_loss_vs_local` 0.03 and `fine_tuning_decisions` | St. Brigid loses 0.052 by federating. The clause makes that loss a decision someone signs, not a footnote (artifacts/runs/charter_v1.2_gate.txt) |

### St. Brigid fine-tuning (the decision recorded in v1.2)
5 local epochs from the shared model, learning rate 0.05, scored on St. Brigid's neutral rows (artifacts/runs/finetune_st_brigid.txt):

| St. Brigid model | Accuracy | vs local only |
|---|---|---|
| Local only | 0.738 | |
| FedAvg (shared) | 0.685 | -0.052 |
| Fine-tuned from FedAvg | 0.718 | -0.020 (within 0.03) |

### Cost of the privacy control (DP noise)
Same charter with only the noise changed. Outputs in artifacts/experiments/.

| DP noise | Overall accuracy | St. Brigid gain | Pinecrest gain | Gate |
|---|---|---|---|---|
| 0.0 | 0.713 | -0.018 | +0.075 | PASS |
| 0.1 | 0.711 | -0.023 | +0.073 | PASS |
| 0.3 (our charter) | 0.694 | -0.052 | +0.030 | PASS |
| 1.0 | 0.631 | -0.093 | -0.042 | BLOCKED (global accuracy, Riverbend floor) |

Our noise level costs 1.9 points of overall accuracy. The cost falls hardest on St. Brigid and Pinecrest. At 1.0 the gate blocks the model, so the charter stops a model that is too noisy to be useful.

### Poisoning test (simulated attack: Riverbend boosts its update)
Secure aggregation has to be off for this test, because trimmed mean needs to see individual updates.

| Setup | Global accuracy | St. Brigid | Gate |
|---|---|---|---|
| No attack | 0.694 | 0.685 | PASS |
| Attack, mean aggregation | 0.6085 | 0.573 | BLOCKED |
| Attack, trimmed mean plus reject updates above norm 6.0 | 0.6735 | 0.655 | BLOCKED (global 0.6735 < 0.68) |

The attack takes 8.6 points off the model and the gate catches it. Trimmed mean wins back 6.5 of those points but not all of them, so the gate still blocks. Evidence: artifacts/runs/attack_mean.txt, artifacts/runs/attack_trimmed_mean.txt.

## Performance
Neutral evaluation set, 400 rows per member, charter v1.2 (artifacts/federation_baselines.json).

| Member | Local only | FedAvg | Centralized | Gain |
|---|---|---|---|---|
| Lakeshore General | 0.723 | 0.715 | 0.708 | -0.007 |
| St. Brigid | 0.738 | 0.685 | 0.720 | -0.052 (fine-tuned to 0.718) |
| Riverbend | 0.693 | 0.6825 | 0.695 | -0.010 |
| Pinecrest Rural | 0.662 | 0.693 | 0.735 | +0.030 |
| Harbor Children's and Adults | 0.708 | 0.695 | 0.695 | -0.013 |

Overall FedAvg 0.694 (AUC 0.739) vs centralized 0.711. Gate PASS.

**The member difference that changed a conclusion: Harbor.** The federated model gives living alone a weight of +0.207, so it raises risk for everyone. At Harbor that is backwards (artifacts/experiments/harbor_lives_alone.txt, artifacts/runs/q5_cross_lens.txt):

| Harbor patients | Count | Actual rate | Model says | Flagged HIGH |
|---|---|---|---|---|
| Lives alone | 129 | 0.31 | 0.46 | 44% |
| Does not | 271 | 0.44 | 0.32 | 19% |

A Harbor call list from this model would put the patients who already get a visiting nurse first and miss the ones at real risk. Harbor only loses 0.013 accuracy by federating, so the v1.2 clause does not force a separate model. Accuracy hides the problem; calibration shows it. Conclusion: Harbor should not use the shared model as is for call lists. It needs fine-tuning on its own data, or lives_alone removed for Harbor. Today the agent policy limits record-level scoring to Lakeshore General, so the agents cannot produce a Harbor call list.

## Limitations and fairness
Evaluated per member, plus one segment check: lives_alone at Harbor, which found the reversal above. We did not check ward or payer segments. Accuracy-based gate clauses can miss a calibration problem like Harbor's. Logistic regression on 14 features, synthetic data, teaching use only.
