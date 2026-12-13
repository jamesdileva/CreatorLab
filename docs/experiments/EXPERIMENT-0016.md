# EXPERIMENT-0016 — Script model bake-off conclusion (llama3.1:8b vs granite3.3:2b)

- date: 2026-11-29T21:56:30.644149+00:00
- method: 3 samples x 3 series x 2 models (EXPERIMENT-0013/0014/0015), draft_only,
  episode_prompt_v3, temperature 0.7; blind sheet BAKEOFF-blind-sheet.md
  (model labels hidden, A/B order randomized, sealed key); judged with rubric:
  voice fidelity, hook/beat/payoff structure, spoken-narration suitability, canon sanity

## Mechanical

| | llama3.1:8b | granite3.3:2b |
|---|---|---|
| success | 9/9 | 7/9 (2 unparseable after retry) |
| avg seconds | ~43 | ~11 |
| words | 44-192 (3/9 in 90-120) | 77-157 (4/7 in 90-120) |

## Blind pairs (revealed)

| pair | series | sample | A | B | pick | winner |
|---|---|---|---|---|---|---|
| 1 | alex-exe | 1 | llama3.1:8b | granite3.3:2b | A | llama3.1:8b |
| 2 | willow | 1 | granite3.3:2b | llama3.1:8b | B | llama3.1:8b |
| 3 | hank | 2 | llama3.1:8b | granite3.3:2b | A | llama3.1:8b |
| 4 | alex-exe | 2 | granite3.3:2b | llama3.1:8b | B | llama3.1:8b |
| 5 | willow | 2 | llama3.1:8b | granite3.3:2b | A | llama3.1:8b |
| 6 | hank | 3 | granite3.3:2b | llama3.1:8b | B | llama3.1:8b |
| 7 | willow | 3 | granite3.3:2b | llama3.1:8b | B | llama3.1:8b |

## Judgment

llama3.1:8b wins 7/7 on quality: first-person in-character spoken narration vs
granite's third-person screenplay drift; real hook/beat/payoff arcs vs flat
endings; correct canon references (seedlings-for-favors, feeding-schedule memory)
vs occasional character confusion. granite's advantages (4x faster, tighter mean
budget) lose to quality at this scale (~40s/draft is trivial for 3-9 episodes),
and its 2/9 hard-failure rate compounds the gap.
Known llama flaw to manage: word-budget variance (44-192); generations are
word-checked before persisting and regenerated when >130 (render cap 45s).

## Decision

OLLAMA_MODEL=llama3.1:8b for the end-to-end final MVP loop (Sprint 26.2).
Blind human confirmation by the user remains open (sheet + sealed key kept).