# Glossary

| Term | Code | Meaning |
|---|---|---|
| Ard | `Ard` | the single store |
| record | `Raw` / `RecordEntry` | zone + time + bytes + name |
| zone | `ZONES` | S F M P H T D R |
| unit | `encode_frame` | fixed-length comparable bytes (12) |
| match | `judge_part` | same zone, byte-for-byte equality |
| gap | `Q_` | failed comparison recorded as an affirmative claim |
| negation | `negate` | old claim moves to N, reason stays in A |
| re-affirmation | `reaffirm` | a negated record returns to A when its reasons fall |
| similarity group | `C_` | a record with its most similar partners |
| whole | `W_` | a similarity group taken as one thing |
| variable | `propose_variable` | region + properties from records |
| property label | `lexicon.LABEL` | opaque id derived from how the property is observed |
| problem ledger | `note_problem` | P1 / P2 / P3 / P4, each with a reason |
| method | `Method` | action + gap + predicted event kind |
| precondition | `lexicon.SPEC` | the record kinds that make a method available |
| same kind | `judge_kind` | appearance: bytes equal |
| same individual | `judge_identity` | trajectory: direction-change sequence continues |
| merge | `bind_hypothesis` | a claim that two records are one individual |
| subject | `components()` | connected component of un-negated merges |
| reference conflict | `identity_conflict` | one individual in two places at once |
| direction domain | `note_direction` | azimuth / elevation / magnitude |
| channel | `sensor_*` | a named reading a sensor produces |
| symbol | `symbolize` | reading → integer on the sensor's own grid |
| interaction signature | `interaction_signature` | four sign bits hashed into a kind |
| report | `social.report` | one agent's statement, checkable by another |
| value rule | `REWARD` | +2 for closing a gap, -1 for a contradiction |
| reflex voice | `run_first_voice` | an involuntary first sound |
| voice bank | `run_alphabet` | letters and digits to tones |
| second-hand | `heard` vs `recorded` | heard about, versus met |
| stigmergy | `run_stigmergy` | change the world; the next agent sees it |

## Conventions

```text
matching is byte equality only
gaps are affirmative records
negation carries a reason; re-affirmation requires the reasons to fall
no thresholds in judgment; where a resolution limit is unavoidable it is a
grid of the sensor, not a number we chose
```
