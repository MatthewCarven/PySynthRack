# `cv_to_audio` — CV To Audio
> Signal-kind bridge: relabels a CV as audio, with an optional gain. The samples are otherwise unchanged.

| Property | Value |
|---|---|
| Category | CV & Utilities |
| Reference class | `CVToAudio` — `src/pysynthrack/modules/cvtoaudio.py` |
| Reference renderer | `_render_cv_to_audio` — `src/pysynthrack/audio/renderers/cv_routing.py` |
| Polyphony | Layout-preserving and stateless: a voice buffer in gives the same rows out, mono in gives mono out |
| Channels | Mono |
| Latency | None |
| External resources | None |

## What it does
A `cv` output cannot be cabled into an `audio` input, so this module opens
that door. Uses: an audio-rate LFO as an oscillator (and its `rate_cv`
then works as an FM input), a fast envelope as a percussive click, or
recording a modulator to disk as a WAV.

## Inputs
| Port | Kind | Meaning, range & units | When unpatched |
|---|---|---|---|
| `cv` | cv | Any CV. | Output is silence (mono). |

## Outputs
| Port | Kind | What it carries (range & units) |
|---|---|---|
| `out` | audio | `cv · gain`, per sample, same layout as the input. |

## Parameters
| Key | Type | Default | Range / options | Unit | What it does |
|---|---|---|---|---|---|
| `gain` | float | `1.0` | UI 0…2; engine unclamped (a negative value inverts) | linear | Scales the signal on the way into audio. |

## Behaviour
- **Neutral:** `gain` 1 is an exact copy.
- No DC blocking: a constant CV becomes a DC offset (inaudible, but it uses
  headroom until the output clip). Patch a highpass if that matters.
- Pitch comes from how fast the CV varies, not its value. No state.
  Non-finite samples pass through.

## Node UI
Standard controls only: a `gain` slider, 0…2.

## Persistence
`gain` is saved.

## Reconstruction notes
- Pinned by tests: unpatched gives silence; gain 1 equals the input (tested
  to 1e-6; exact in the reference); gain scales and a negative gain inverts; voice and mono layouts are preserved.
  An audio-rate LFO through the module sounds as an oscillator at the LFO
  rate, and LFO → LFO `rate_cv` → bridge gives FM.
