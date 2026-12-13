# Individual contribution statements

One paragraph per person. Each person edits their own section, in their own words, and commits it from their own GitHub account.

Note on the git log: the Dec 6 evidence runs for Zhihao, Aastha and Koyal were run in Denise's Codespace with the team working together, so those commits show Denise as the author. Each statement below says who ran which part.

## Denise Anciola, denisecanciola99
Role: descriptive specialist, governance and CI.
What I built: the two-page proposal and the Nov 17 consortium switch (config.py, the federation charter and the agent policy, first gate PASS). On Dec 6 I added five tools, one per lens plus approval_brief, along with the BRIEF lines on the approval prompt (agent/loop.py), the router fix and agent policy v1.1. I merged Bear's separate repo into the team repo, ran Q1 (artifacts/runs/q1_descriptive.txt), and committed the team's evidence runs from my Codespace. On Dec 13 I ran the seeded regression (red run 49176893522, green run 49177090774), updated the governance documents to charter v1.2, and assembled and submitted the final report.
What I decided: I set the CI gate at a pass rate of 1.0 instead of the template's 0.85. With nurse approvals deleted from the policy, the system still scored 0.86, and a system that books calls without a nurse should never pass.
What I learned: a model can pass every accuracy check and still be wrong in a way that matters. Harbor lost only 0.013, but the model ranked its patients backwards on living alone, and only a calibration check caught it.
What I would do differently: keep the whole team in one repo from day one, each person committing their own part. Part of our work lived in a separate repo with no CI, and merging it cost an afternoon.

## Bear Zelaya, BearZelaya87
Role: coordinator and demo.
What I built: short hospital names in the router (953118f) and prescriptive routing for who gets calls, visits and pharmacist flags (a9691cf). I added four tools: top_segments_consortium_wide, compare_at_same_profile, calibration_check and recommend_by_driver, our rule 2 (4d5cfc8, cd66fba). I also did the DP noise experiments and the Harbor living-alone finding (0441bea), the first demo logs (06f79c4), the gold set expansion with policy overrides and the first seeded regression (9dbe4f4), and first drafts of five governance documents (d993cbf). On Dec 6 I wrote agent policy v1.2, with its change log and the Team 3 owner line, in Denise's Codespace.
What I decided: rule 2, that the action depends on why a patient is at risk, not just how high the score is. A home-related reason gets a home visit instead of a call, and a medication reason adds a pharmacist flag.
What I learned: a router bug can be as dangerous as a missing permission. Before my short-name fix, a question about Pinecrest was quietly answered about Lakeshore, and only a test caught it.
What I would do differently: work in the team repo from the start, so CI checked my tools as I built them instead of after the merge.

## Zhihao Xia, Xavier980711
Role: predictive specialist and the federation.
What I did: the federation experiments, run Dec 6 in Denise's Codespace. These were the floor test (a 0.69 floor blocks on Riverbend at 0.6825), the poisoning attack from Riverbend (0.6085, blocked) and the trimmed-mean defense (0.6735), charter v1.1 (member floor 0.66) and charter v1.2 (the 0.03 loss clause and the St. Brigid fine-tuning, 0.685 to 0.718), plus Q3 (artifacts/runs/q3_predictive.txt). I also reviewed the model card and privacy analysis.
What I decided: the charter v1.2 clause that no hospital may lose more than 0.03 against training alone without a recorded fine-tuning decision. St. Brigid was losing 0.052 while the gate still passed.
What I learned: privacy and defense controls pull against each other. Trimmed mean stops a poisoned update only if secure aggregation is off, so we kept secure aggregation and let the gate block a poisoned model.
What I would do differently: make the fine-tuning decision change what is deployed. Right now the gate only checks that a decision is written down; the fine-tuned model is not saved or used.

## Aastha Malhotra, am-malhotra
Role: diagnostic specialist.
What I did: the diagnostic lens. I ran Q2 and Q5 on Dec 6 in Denise's Codespace (artifacts/runs/q2_diagnostic.txt, q5_cross_lens.txt). Q2 showed St. Brigid 0.054 higher than Lakeshore at the same age and comorbidity, in 9 of 9 bands. Q5 showed living alone flips at Harbor (-0.04 against +0.04 to +0.27 elsewhere), and the model predicts 0.46 where the actual rate is 0.31. I also reviewed report section 2.
What I decided: to treat St. Brigid's gap as a base-rate difference, not a different population, because the features differ by at most 0.08 sd while the rate gap holds in every band.
What I learned: the diagnostic lens is what found our biggest problem. The Harbor reversal didn't show up in any accuracy number; it took comparing one feature across hospitals and then checking calibration.
What I would do differently: run the feature-by-hospital comparison for every feature at the start, not only living alone, so other flips would surface before the model was trained.

## Koyal Vijay Rathod, koyalade123-cloud
Role: prescriptive specialist and approvals.
What I did: the prescriptive lens and the approval gate. On Dec 6 in Denise's Codespace I ran Q4 as the approving nurse, approving two calls and rejecting the third (artifacts/runs/q4_approve_reject.txt), and ran the Pinecrest scope refusal (artifacts/runs/scope_refusal_pinecrest.txt). I typed the approvals in the demo, and I reviewed the approval design and report section 5.
What I decided: that the nurse should see the reason before saying yes. The BRIEF lines show the risk, the top drivers, the action rule 2 picked and the model's prohibited uses, so an approval is a real decision and not a rubber stamp.
What I learned: a "no" has to actually stop something. In our design a rejection means the action does not run and the task ends, and that is what makes the approval gate more than a checkbox.
What I would do differently: count human approvals separately from the automatic ones in the gold set runs from the start. Most logged approvals were automatic, which says nothing about whether a person read the brief.