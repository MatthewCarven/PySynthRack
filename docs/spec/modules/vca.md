# `vca` — VCA
> Voltage-controlled amplifier: audio × CV × gain, sample by sample. The stage that makes an envelope audible.

| Property | Value |
|---|---|
| Category | Routing & VCA |
| Reference class | `VCA` — `src/pysynthrack/modules/vca.py` |
| Reference renderer | `_render_vca` — `src/pysynthrack/audio/renderers/cv_routing.py` |
| Polyphony | Voice-aware and stateless: multiplies row by row. The output takes the wider input's layout. Mono × mono gives mono. A voice buffer × a mono signal, either way round, gives that voice buffer, and every row shares the mono signal. A one-row voice buffer is shared the same way. Two voice buffers with **different row counts** (neither of them one row) make the render fail; see Behaviour |
| Channels | Mono |
| Latency | None |
| External resources | None |

## What it does
Put audio into `audio` and an envelope (or any CV) into `cv`. The output is
the audio shaped by the CV: the classic keyboard → VCA ← ADSR chain. With
`cv` unpatched it is a plain gain trim.

## Inputs
| Port | Kind | Meaning, range & units | When unpatched |
|---|---|---|---|
| `audio` | audio | Signal to amplify. The port is named `audio`, not `in`. | Output is silence (mono). |
| `cv` | cv | Linear amplitude, per sample, no depth knob: `out[n] = audio[n] · cv[n] · gain`. Typically unipolar 0…1. It is not clamped: negative values invert the signal and values above 1 amplify it. | Counts as 1: `out = audio · gain`. |

## Outputs
| Port | Kind | What it carries (range & units) |
|---|---|---|
| `out` | audio | `audio · cv · gain`, not clipped. Its layout follows the Polyphony row. |

## Parameters
| Key | Type | Default | Range / options | Unit | What it does |
|---|---|---|---|---|---|
| `gain` | float | `1.0` | UI 0…2; the engine does not clamp it (a negative value inverts) | linear | Fixed gain applied on top of the CV. |

## Behaviour
- A plain per-sample product: no smoothing, no state, no latency. An
  audio-rate CV therefore gives amplitude or ring modulation.
- **Neutral:** with `cv` unpatched and `gain` at 1, the output equals the input
  bit for bit.
- Layouts. A per-voice envelope on voice audio with the same row count
  shapes each voice separately. A mono CV on voice audio applies to every
  voice alike, e.g. a channel-wide swell. A voice-buffer CV on mono audio
  fans the one signal out into rows, each row being audio × that row's CV.
- **Row-count mismatch (reference defect, flagged).** Two voice buffers with
  different row counts, neither of them one row (e.g. 16-row `keyboard` audio
  with a `chord`-gated 4-row envelope), make every block fail, note or no
  note: the engine goes silent (engine chapter §6.8), a recompile only fails
  again, and the patch stays silent until one of the two cables changes. An
  offline render aborts and writes no file. A port should define a rule
  instead (engine chapter §5.4), e.g. the larger row count with the shorter
  input's row 0 lent to the rows it lacks.
- Non-finite samples are not scrubbed; they pass through the product.
- A `gain` edit takes effect at the next block, unramped, so a large jump can
  click.

## Node UI
Standard controls only: a `gain` slider, 0…2.

## Persistence
`gain` is saved. The module has no runtime state.

## Reconstruction notes
- Reference: a plain per-sample product.
- Pinned by tests: with `cv` unpatched the module passes the signal at unity
  and `gain` scales it; `cv` multiplies sample by sample; an unpatched
  `audio` gives silence. Voice × voice multiplies per row (an idle row's 0
  silences that voice only). Voice audio × mono CV applies the CV to every
  row. Mono × mono stays mono. Voice audio with no CV keeps its layout. In a
  full keyboard → VCA ← ADSR chain, a released voice decays while a held one
  sustains.
