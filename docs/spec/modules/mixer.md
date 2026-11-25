# `mixer` — Mixer
> Four-channel mono audio mixer: per-channel gain trims, per-channel VCA-style gain CVs, and a master gain.

| Property | Value |
|---|---|
| Category | Routing & VCA |
| Reference class | `Mixer` — `src/pysynthrack/modules/mixer.py` |
| Reference renderer | `_render_mixer` — `src/pysynthrack/audio/renderers/cv_routing.py` |
| Polyphony | Mono. Every input is summed over its rows before use (the house collapse), and that includes the gain CVs. The output is always mono |
| Channels | Mono |
| Latency | None |
| External resources | None |

## What it does
Sums up to four audio sources with a level trim on each and one master
level. Each channel also has a CV jack that acts as a built-in VCA. An
envelope there swells that channel; an LFO and its inverse on two channels
make an auto-crossfade.

## Inputs
| Port | Kind | Meaning, range & units | When unpatched |
|---|---|---|---|
| `in1` | audio | Channel 1 source. | The channel adds nothing. |
| `in2` | audio | Channel 2 source. | The channel adds nothing. |
| `in3` | audio | Channel 3 source. | The channel adds nothing. |
| `in4` | audio | Channel 4 source. | The channel adds nothing. |
| `gain1_cv` | cv | Channel 1 amplitude, per sample, linear, no depth knob: the channel becomes `in1 · gain1 · cv[n]`. Ignored while `in1` is unpatched. | Counts as 1. |
| `gain2_cv` | cv | Same, for channel 2. | Counts as 1. |
| `gain3_cv` | cv | Same, for channel 3. | Counts as 1. |
| `gain4_cv` | cv | Same, for channel 4. | Counts as 1. |

## Outputs
| Port | Kind | What it carries (range & units) |
|---|---|---|
| `out` | audio | `master · Σᵢ (gainᵢ · cvᵢ · inᵢ)`, mono and not clipped. |

## Parameters
| Key | Type | Default | Range / options | Unit | What it does |
|---|---|---|---|---|---|
| `gain1` | float | `1.0` | UI 0…2; engine unclamped (negative inverts) | linear | Channel 1 trim. |
| `gain2` | float | `1.0` | UI 0…2; engine unclamped | linear | Channel 2 trim. |
| `gain3` | float | `1.0` | UI 0…2; engine unclamped | linear | Channel 3 trim. |
| `gain4` | float | `1.0` | UI 0…2; engine unclamped | linear | Channel 4 trim. |
| `master` | float | `0.7` | UI 0…2; engine unclamped | linear | Gain applied after the sum. The default 0.7 leaves headroom when several channels add up. |

## Behaviour
- Every product is per sample. A CV of 0 silences only its own channel.
  Complementary CVs (`cv` and `1 − cv`) on two copies of one signal rebuild
  that signal.
- **No clipping here.** A hot mix keeps its headroom into downstream filters;
  only the output buses clip (engine chapter §6.6).
- **Voice buffers are collapsed by summing, gain CVs included.** A channel
  fed with voice audio plus a per-voice envelope on its gain CV therefore
  gives (Σ audio rows) × (Σ envelope rows), not a per-voice VCA. Two voices
  sounding at envelope 1 double the channel's gain. Put a `vca` before the
  mixer for per-voice shaping. (Flagged.)
- With nothing patched the output is silence.
- Non-finite samples pass through. Parameter edits apply at the next block,
  unramped.

## Node UI
Standard controls only: five sliders, 0…2 each.

## Persistence
All five parameters are saved. The module has no runtime state.

## Reconstruction notes
- Reference: four scaled channels summed, then multiplied by `master`.
- Pinned by tests: no inputs gives silence; unpatched channels add nothing;
  two constants at unity with master 1 sum exactly; one channel's gain
  scales only that channel; master scales everything. With no gain CVs
  patched, the output is bit-identical to the plain trimmed sum. The CV is
  per-sample (a ramp shapes the channel exactly), a zero CV silences only its
  channel, and a `cv` / `1 − cv` crossfade sums back to the source.
