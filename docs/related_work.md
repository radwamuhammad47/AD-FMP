# Related work: verification notes (checked 2026-10-21)

Sources were fetched from arXiv, PMLR and GitHub on the date above. Statements are limited to
what those pages say; nothing below is inferred from memory unless marked.

| Work | Verified status | Relevance to AD-FMP | Reused? |
|---|---|---|---|
| **When Does Test-Time Physical Diagnosis Pay? A Frozen Policy Buys Evidence It Never Reads** (Z. Zhang, arXiv 2609.22299, 2026-09-14) | Paper exists. No code release found. | Closest work. Defines six ordered conditions (reference, identifiability, evidence use, decision value, selection value, safe realization). Main finding: a frozen decoder acquired informative traces but "does not change its choice" on unseen mechanisms. Environments: custom sims (stick-slip friction, actuation delay, compliance), Meta-World, DMC. No grasp/payload task. | Its six conditions are adopted as **explicit gates** in our evaluation. Our correction layer must provably read the evidence (we log decision changes per posterior). |
| **TeAR: Test-Time Adaptation of Manipulation Policies Under Actuator Degradation** (Sagar & Senanayake, arXiv 2609.36182, 2026-09-28) | Paper exists. No code link on abs page. | A learned Transformer maps telemetry + proposed action to a rectified action (passive, no probing). It is the "learned action-correction" approach our spec says we are *not*. A useful passive comparator conceptually. | No |
| **ASID: Active Exploration for System Identification in Robotic Manipulation** (ICLR 2024, arXiv 2404.12308) | Code at WEIRDLabUW/asid: one commit, **no license file**, Python 3.9 + stable-baselines3, trains RL exploration policies with a Fisher-information objective. | Active sysID baseline concept (Fisher information over physical parameters). Its goal is to identify parameters for sim-to-real, not to fix a frozen policy at test time. | **Not cloned** (no license, heavy RL training). We implement a Fisher/A-optimal probe score as an alternative objective in our probe selector, with attribution. |
| **OnlineSafeSysID** (roahmlab) | Code exists: Kinova Gen3, ROS2, C++, needs HSL; provably safe exciting trajectories plus bounded payload inertial-parameter ID. | It is the established *payload identification* reference. Our sysID baseline uses the classical form of the same idea: least-squares payload mass from the measured wrist wrench during a quasi-static hold. | **Not cloned** (different robot, heavy stack). Method concept only. |
| **RoboMD** (Sagar et al., arXiv 2412.02818, v4 2026-05-18; current title "Uncovering Robot Vulnerabilities through Semantic Potential Fields") | Paper exists. | **Offline**, pre-deployment discovery of policy vulnerabilities with deep RL and a VLM embedding. Not test-time diagnosis. | No |
| **TapSampling** (Zhao et al., ICML 2026, PMLR 306) | Paper and code at aipixel/TapSampling. | Inference-time action sampling with a progress verifier for generalist policies. Improves a frozen policy without finetuning, but has no physical diagnosis. | No |

## Implication for the novelty claim

2609.22299 already shows that *identification ≠ adaptation*. Our claim must therefore be narrower and
testable. For a frozen manipulation policy plus an explicit, interpretable belief-to-correction layer,
does **actively** choosing the probe improve the *downstream decision* relative to passive diagnosis,
random or fixed probing, a fixed correction, and a classical payload-sysID baseline? We also need to check
each of the six conditions explicitly, including whether the decision actually depends on the
diagnosed cause ("decision value") and beats one fixed intervention ("selection value").
