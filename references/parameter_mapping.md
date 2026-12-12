# Parameter Mapping
## Mapping Table
| Parameter ID | Config Path | Implemented Value | Source Paper ID | Evidence (quote/figure/table) | Decision Type | Notes |
|---|---|---|---|---|---|---|
| P01 | task SOAs | 50/150/300/600/1000 ms | PASHLER1994 | PRP manipulates S1-S2 onset separation | adapted | Samples short to nonoverlap range |
| P02 | task responses | two distinct 2-choice tasks | PASHLER1994 | separate speeded responses to S1 and S2 | direct | auditory then visual |
| P03 | timing.response_window | 2000 ms after S2 | inferred | finite implementation deadline | inferred | both tasks monitored |
| P04 | task priority | Task 1 prioritized | PASHLER1994 | standard bottleneck instructions | direct | answer both quickly |
| P05 | stimuli.tone_low / tone_high | 40 ms | inferred | matched duration below shortest SOA | inferred | preserve originals and avoid stage cutoff |
