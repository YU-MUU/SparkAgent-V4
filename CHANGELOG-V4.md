# V4.0

V4.0 is its own release. It fixes four inconsistencies in the earlier 3.8 line:
the judgment layer said gaps are affirmative, while the reward table and the N
zone treated them as errors.

## 1. A gap costs nothing

`_open_gap_for()` no longer records `contradiction` (−1). Seeing something new
is not an error. `run_relations.py` / a stream of 200 novel units now ends at
`reward_total 0.0` instead of −200.

## 2. Negation needs a grounded reason

`negate()` refuses a reason whose `grounds` are empty, and records
`negate_refused`. Before, `affirm("R", t, key="because I said so")` followed by
`negate(gap, that)` turned a −1 gap into +1.

## 3. "Not equal" is not a negation

`judge_part()` failure comparisons are indexed as `U`, not `N`. The N zone now
only holds claims that were actually negated with reasons.

## 4. One value rule

`SELF_DISCOUNT` (0.1) is removed. `reward()` is the table: resolution +2,
contradiction −1, everything else 0.

## Not changed

The selection rule of DESIGN §7 is not implemented in `MethodBook`; it stays in
the experiment scripts. Documented so paper and code agree.

Tests: 114 pass.
