# Task Logic Audit
## 1. Paradigm Intent
Measure the psychological refractory period: Task-2 response time increases as the stimulus-onset asynchrony (SOA) from Task 1 decreases, consistent with a central response-selection bottleneck.
## 2. Block/Trial Workflow
Instruction -> 20 practice trials -> practice summary -> 160 scored trials -> SOA summary. Trial: fixation 500 ms -> auditory S1 and Task-1 monitoring for the SOA -> visual S2 and joint response monitoring for 2000 ms -> ITI 500 ms.
## 3. Condition Semantics
SOA is 50, 150, 300, 600, or 1000 ms. S1 is low/high tone (F/J); S2 is X/O (K/L). The 2 x 2 x 5 design is balanced.
## 4. Response and Scoring Rules
Task 1 is prioritized, but either response can occur when its stimulus is available. R1 before S2 is retained; otherwise it is captured in the joint window. RT1 is relative to S1, RT2 relative to S2. Accuracy and mean correct RT2 by SOA yield the PRP effect.
## 5. Stimulus Layout Plan
Fixation and letters are centered. S1 is auditory with fixation visible. S2 is one large centered letter. Distinct left/right key pairs prevent response ambiguity.
## 6. Trigger Plan
Triggers identify fixation, low/high S1, X/O S2, each response key, timeout, ITI, and boundaries.
## 7. Architecture Decisions (Auditability)
Condition factors are preplanned and balanced. StimUnit `count_responses` captures responses throughout fixed-duration SOA/joint windows without shifting S2 onset. PsyFlow owns identity, timing, triggers, and context.

The SOA-only labels do not specify the simultaneous letter and tone identities. The planner precompiles every factorial cell with both keys before BlockUnit consumes it. F/J and K/L are fixed protocol mappings shared by the scoring logic, prompts and trigger map. Use the observed flip gap for late R1. Trigger 60 marks silence across the entire joint window. A missing individual response is identified by its separate timeout field.
## 8. Inference Log
The concrete tone frequencies (440/880 Hz), X/O mapping, five SOAs, 2-second post-S2 window, and trial counts are canonical-compatible implementation choices synthesized from the review literature.

The matched 40 ms crops are an implementation choice to fit the shortest SOA on both platforms. Physical audio latency and same-frame key losses require independent device checks.
