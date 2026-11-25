# `combiner` — Combiner
> Bare four-input audio summer at unity gain, with no controls: a structural join for parallel paths.

| Property | Value |
|---|---|
| Category | Routing & VCA |
| Reference class | `Combiner` — `src/pysynthrack/modules/combiner.py` |
| Reference renderer | `_render_combiner` — `src/pysynthrack/audio/renderers/cv_routing.py` |
| Polyphony | Mono. Each input is summed over its rows (the house collapse), so inputs with any row counts can be mixed. The output is always mono |
| Channels | Mono |
| Latency | None |
| External resources | None |

## What it does
Adds up to four audio signals with no level controls: crossover bands
rejoined, parallel filter paths stitched back together, a dry and a wet path
summed. It does the same as a `mixer` with every gain and the master at 1.0.

## Inputs
| Port | Kind | Meaning, range & units | When unpatched |
|---|---|---|---|
| `in1` | audio | A source to add. | Adds nothing. |
| `in2` | audio | A source to add. | Adds nothing. |
| `in3` | audio | A source to add. | Adds nothing. |
| `in4` | audio | A source to add. | Adds nothing. |

## Outputs
| Port | Kind | What it carries (range & units) |
|---|---|---|
| `out` | audio | `in1 + in2 + in3 + in4`, mono and not clipped. Silence when nothing is patched. |

## Parameters
None.

## Behaviour
- Per-sample sum at unit gain, with no state or latency. Not clipped: only the
  output buses clip.
- Non-finite samples pass through.

## Node UI
Input jacks and the output only; no controls.

## Persistence
Nothing beyond the module itself; no runtime state.

## Reconstruction notes
- Pinned by tests: nothing patched gives silence; two oscillators sum to
  their sample-wise sum; unpatched inputs add nothing; one source can feed
  several combiner inputs (fan-out), each copy counting.
