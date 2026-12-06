# Design

## 1. One operation

Two units are the same if and only if their bytes are identical. Everything the
system knows is a record of a comparison that was made and its outcome.

## 2. Records, not tables

```text
match    → an index
failure  → a gap: "the data are insufficient here"
negate   → the claim moves to N, the reason stays in A
```

A gap is affirmative. It is not an error, and it does not disappear: it waits
for the bytes that would close it.

## 3. Three relations, not one

The most important change in this version: **identity is not appearance.**

```text
match            bytes equal                     "is it the same reading?"
same kind        appearance equal                "is it the same kind of thing?"
same individual  trajectory continues            "is it the same one?"
```

These are recorded separately and may disagree. Two identical red spheres are
*same kind* and *not the same individual*; that is not a contradiction. A thing
that changed its appearance is *not same kind* and *may be the same individual*;
that is the contradiction worth recording.

## 4. Identity by evidence, not by guessing

No single channel is trusted to answer "which one".

```text
vision      appearance and trajectory (left/right, approaching/receding)
hearing     frequency: two sources with different pitches are different things
touch       vibration: only the one that sounds vibrates
```

Each channel answers only what it can. When none can, the system records
"undecided" rather than merging or splitting on a guess.

## 5. Binding is a constraint, not co-occurrence

Two things co-occurring in the field of view are not a window; the glass and
the frame are a window because pushing one moves the other.

```text
push one, see whether the relation survives
```

## 6. Knowledge drives the method, not the score

A method is available when the records it needs are present *and belong to this
gap*. No cumulative score decides; new knowledge makes new methods available,
and a shelved gap wakes up when that knowledge arrives.

## 7. One value rule

Every action is scored by one rule: closing a gap is +2, opening a contradiction
is -1. Nothing else. Nothing is accumulated. An action that just contradicted is
dropped; an untried action is tried; otherwise the most recent resolution is
repeated. The rule is what makes speech a choice rather than a reflex: the first
sound happens because the agent is uncomfortable, and the choice of which sound
to repeat happens because one of them drew a response.

## 8. Social behaviour is not required

Agents explore because a thing is not yet recorded, not because a goal was given.
They can meet, speak through walls, and learn each other's voices. Three
negative results are kept in the repository: with no trigger nobody speaks; with
no consequence attaching to speech the choice never converges; with three agents
and two sources the division appears without any rule about taking turns.

## 9. What is deliberately absent

```text
no thresholds in judgment
no confidence, no counts, no stability as a criterion
no physics inside judgment (only tests: "one thing cannot be in two places")
no hardware
```

## 10. Known limits

```text
the encoder is hand-written; exact matching is fragile under noise
appearance matching is highly ambiguous (39% of units have multiple exact matches)
"only direction change as trajectory" was measured and is insufficient alone
identity across occlusion is not solved
```

## 11. What this is not

Not a robot, not a product, not a claim about consciousness. It is a record of
how far one operation can be pushed, and where it stops.
