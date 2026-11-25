# `cv_combiner` — CV Combiner
> Sums or averages up to four CV signals into one, so several modulators can drive one destination.

| Property | Value |
|---|---|
| Category | Routing & VCA |
| Reference class | `CVCombiner` — `src/pysynthrack/modules/cvcombiner.py` |
| Reference renderer | `_render_cv_combiner` — `src/pysynthrack/audio/renderers/cv_routing.py` |
| Polyphony | Mono. Each input is summed over its rows (the house collapse) before combining. The output is always mono |
| Channels | Mono |
| Latency | None |
| External resources | None |

## What it does
Each CV jack takes a single cable, so an LFO and an ADSR cannot both feed one
cutoff directly. Merge them here first. `sum` stacks the sources the
analog way; `average` blends them without doubling the depth.

## Inputs
| Port | Kind | Meaning, range & units | When unpatched |
|---|---|---|---|
| `in1` | cv | A CV source. | Adds nothing and does not count toward `average`. |
| `in2` | cv | A CV source. | Adds nothing and does not count toward `average`. |
| `in3` | cv | A CV source. | Adds nothing and does not count toward `average`. |
| `in4` | cv | A CV source. | Adds nothing and does not count toward `average`. |

## Outputs
| Port | Kind | What it carries (range & units) |
|---|---|---|
| `out` | cv | `sum`: Σ of the patched inputs. `average`: that sum ÷ the number of patched inputs. With nothing patched: 0. |

## Parameters
| Key | Type | Default | Range / options | Unit | What it does |
|---|---|---|---|---|---|
| `mode` | enum | `"sum"` | `"sum"`, `"average"` | — | How inputs combine. Any value other than `"average"` sums. |

## Behaviour
- Per sample, with no state. In `sum`, two ±1 LFOs give a ±2 swing; into a
  1 V/oct destination that is two octaves.
- `average` divides by the count of **patched** inputs only. One patched input
  passes through unchanged in either mode.
- Summing several pitch CVs, or summing the rows of a voice-buffer pitch CV,
  rarely makes musical sense; the module does it anyway.
- Non-finite samples pass through.

## Node UI
A `mode` dropdown (`sum` / `average`). `out` shows the standard CV meter.

## Persistence
`mode` is saved. The module has no runtime state.

## Reconstruction notes
- Pinned by tests: nothing patched gives silence; `sum` adds; `average`
  divides by the number of patched inputs; the mode list is exactly `sum`,
  `average`, and the dropdown uses this module's own list.
