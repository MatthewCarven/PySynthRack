# `cv_math` — CV Math
> Two-input CV algebra with all seven functions live at once: min, max, average, difference, product, rectify, invert.

| Property | Value |
|---|---|
| Category | CV & Utilities |
| Reference class | `CVMath` — `src/pysynthrack/modules/cv_math.py` |
| Reference renderer | `_render_cv_math` — `src/pysynthrack/audio/renderers/cv_routing.py` |
| Polyphony | Voice-aware and stateless. Mono operands give mono outputs. If either operand is a voice buffer, **every** output is a voice buffer, and a mono (or one-row) partner is shared by all rows. Two voice operands with different row counts (neither of them one row) are cut to the **smaller** count, and the extra rows are dropped |
| Channels | Mono |
| Latency | None |
| External resources | None |

## What it does
The voltage counterpart of `logic`: it compares and multiplies two
modulators. Examples: `min` of an envelope and an LFO is the LFO ducked by
the envelope; `mult` of an envelope and a vibrato LFO is delayed vibrato;
`rect` folds a bipolar LFO into a unipolar one at twice the rate. You change
behaviour by moving cables; there are no settings.

## Inputs
| Port | Kind | Meaning, range & units | When unpatched |
|---|---|---|---|
| `a` | cv | Operand A. | Reads 0. |
| `b` | cv | Operand B. | Reads 0. |

## Outputs
| Port | Kind | What it carries (range & units) |
|---|---|---|
| `min` | cv | min(a, b). With `b` unpatched: a's negative half-wave. |
| `max` | cv | max(a, b). With `b` unpatched: a's positive half-wave. |
| `avg` | cv | (a + b) · 0.5. |
| `diff` | cv | a − b. With `b` unpatched: exactly a. |
| `mult` | cv | a · b. Silent if either operand is unpatched. |
| `rect` | cv | \|a\| (full-wave rectified). |
| `inv` | cv | −a. |

## Parameters
None.

## Behaviour
- Every output is computed per sample and is exact: that operation on the
  input samples, rounded once.
- Both inputs unpatched: every output is mono silence.
- `rect` and `inv` depend only on `a`. When `b` is a voice buffer and `a` is
  mono, they still come out as that voice buffer (rows identical) so every
  jack has the same width.
- Non-finite values propagate: NaN in either operand gives NaN from `min`
  and `max` too.

## Node UI
Jacks only, with no parameter controls. Each output shows the standard CV
meter.

## Persistence
Nothing beyond the module itself; no runtime state.

## Reconstruction notes
- Pinned by tests: each output matches the plain operation exactly. `min`/`max` behave as analog AND/OR. A lone `a` gives the
  normalled identities (half-waves, a/2, `diff` = a bit-exact, `mult` 0);
  a lone `b` gives `diff` = −b and `rect`/`inv` = 0. Both unpatched gives
  zeros and keeps no state. Voice × mono shares the mono operand, and
  `rect`/`inv` come out voiced. One voice row equals mono. Voice widths
  4 and 2 give 2 rows. Renders are pure.
- The truncate-to-smaller rule for mismatched row counts is specific to
  this module; others use different rules (engine chapter §5.4). Flagged.
