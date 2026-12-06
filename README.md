# SparkAgent V4.0

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24887864.svg)](https://doi.org/10.5281/zenodo.24887864)
[![Paper](https://zenodo.org/badge/DOI/10.5281/zenodo.24887887.svg)](https://doi.org/10.5281/zenodo.24887887)

Recognition starts from one operation: two units are the same if and only if
their bytes are identical. On top of it the system records indexes, gaps,
negation with reasons, re-affirmation, similarity groups, variables, problems,
and methods. One value rule binds every action: closing a gap is worth +2,
opening a contradiction is worth −1, and nothing else is worth anything.

Three questions are kept apart:

```text
match            is this the same reading?        bytes
same kind        is this the same kind of thing?  appearance
same individual  is this the same one?            trajectory, sound, touch
```

Two identical spheres are same kind and not the same individual. That is not a
contradiction; a thing that changed appearance and kept its trajectory is.

## Author contributions and AI use

The architecture, the doctrine (byte-exact matching, affirmative gaps, negation
with reasons, the single +2/−1 rule), the experiment design and the reading of
the results are the human author's. The implementation, refactoring, tests and
the demo video were written by an AI assistant (DeepSeek Harness) acting as a
programmer under the author's direction. The AI is not an author and makes no
scientific claim; every claim and every error here is the human author's.

## V4.0 changes

V4.0 fixes four places where the implementation contradicted its own doctrine:

```text
1  opening a gap costs nothing (it used to be −1 as "contradiction")
2  negate() requires a reason with grounds
3  "not equal" is a comparison (U index), not a negation (N zone)
4  the self-discount is removed: +2 / −1, nothing else scales it
```

Why, with the before/after numbers, is in `CHANGELOG-V4.md`.
The selection rule of the Design section is not in the core; it stays in the
experiment scripts. The paper is `paper_v4.pdf`.

## What is here

```text
Body/core.py     the store: zones, exact matching, gaps, negation,
                 re-affirmation, similarity groups, wholes, variables,
                 problem ledger, direction, relations, subject by reference
Body/field.py    encoder: pixels -> fixed-length units
Body/lexicon.py  the external vocabulary
world_v2.py      a small 3D world: colour, sound, touch, wind, limbs
probe_engine.py  sensors -> channels -> symbols
expr.py          expression layer: names, sentences, checking
social.py        two agents: joint reference by shared action
tests/           114 unit tests
run_*.py         the experiments quoted in RESULTS
demo_v4.py       three subjects, two sources, and the four V4 rules
demo_v4.mp4      the same run: A/B/C first-person views + god view (11 s)
demo_v4_preview.png  one frame of the video
```

## Optional tests (social)

```bash
python run_three_agents.py   # three agents, two sources: same kind vs same one
python run_voice.py          # per-agent voices, learning to understand each other
python run_value_base.py     # +2/-1 as the only value: switching actions
python run_both_social.py    # glass that needs two, spheres that vanish, voices
python run_rooms.py          # three rooms, no goal, language through walls
python run_first_voice.py    # a first sound that is a reflex, then a choice
```

None of these need a display; they print numbers.

## Quick start

```bash
pip install -r requirements.txt
python -m unittest discover -s tests
python demo_v4.py
python run_relations.py
python run_multimodal_id.py
python run_knowledge_only.py
```

## Status

Research prototype. All sensors are simulated. No hardware has been attached.

## License

AGPL-3.0-or-later.