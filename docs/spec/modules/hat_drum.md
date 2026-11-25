# `hat_drum` — Hat Drum
> Hi-hat from six detuned square waves high-passed near 7 kHz; closed and open triggers share one voice, closed chokes open.

| Property | Value |
|---|---|
| Category | Sources |
| Reference class | `HatDrum` — `src/pysynthrack/modules/drums.py` |
| Reference renderer | `_render_hat` — `src/pysynthrack/audio/renderers/physical.py` |
| Polyphony | Mono (one hat). A voice-buffer trigger is summed over its slots before edge detection; a voice-buffer `vel` collapses to its loudest slot at the edge sample (each input on its own, so slot counts never interact) |
| Channels | Mono |
| Latency | None — a hit starts on its edge sample |
| External resources | None |

## What it does
The classic metallic hi-hat: a stack of six inharmonically tuned square waves, high-passed so
only the sizzle remains. One module has both a closed (tight) and an open (ringing) trigger; a
closed hit cuts off a ringing open hit, like the pedal coming down. `tone` moves the stack from
dark and trashy to thin and bright.

## Inputs
| Port | Kind | Meaning, range & units | When unpatched |
|---|---|---|---|
| `closed_trigger` | gate | Each rising edge (crossing above 0.5) fires a closed hit (`decay_closed`) and chokes any sounding hit. | No closed hits. |
| `open_trigger` | gate | Each rising edge fires an open hit (`decay_open`), replacing a previous open hit. | No open hits. |
| `vel` | cv | Hit level `max(0, vel)` from whichever edge fired, latched; scales the hit linearly. Above 1 is honoured; ≤ 0 is a silent hit (it still chokes / fades like a real hit). | 1. |

## Outputs
| Port | Kind | What it carries (range & units) |
|---|---|---|
| `out` | audio | The hat × `level`. Before `level` a velocity-1 hit peaks at ≈ 1. |

## Parameters
| Key | Type | Default | Range / options | Unit | What it does |
|---|---|---|---|---|---|
| `decay_closed` | float | `60.0` | UI 10…500; engine clamps 10…300 | ms | t60 of a closed hit. |
| `decay_open` | float | `400.0` | UI 20…1500; engine clamps 50…1500 | ms | t60 of an open hit. |
| `tone` | float | `400.0` | 200…1600 | Hz | Base frequency of the square stack. The high-pass is fixed, so a low base packs more partials into the band (denser, noisier, trashier) and a high base leaves it sparse and more pitched (thin). |
| `tune` | float | `0.0` | −12…12 | st | Shifts the stack on top of `tone`. |
| `level` | float | `0.6` | UI 0…1; engine applies it unclamped | × (linear) | Output level; acts live, also on a hit already sounding. |

## Behaviour
- **The hit:** six square waves at `tone·k·{1, 1.342, 1.523, 1.782, 2.011, 2.312}` (`k =
  2^(tune/12)`), summed, high-passed at 7 kHz (or 0.4·sample-rate if lower; steep, 24 dB/oct),
  normalised to peak 1, × `e^(−t·ln(1000)/decay)`. Stops after `decay·4/3` (≈ −80 dB). The
  squares are not band-limited; their mild aliasing is part of the sound.
- **No randomness:** every hit with the same settings is identical.
- **Choke:** a closed hit fades out every sounding hit (closed and open) linearly over 2 ms while
  it starts; an open hit fades out only a previous open hit — a ringing closed hit continues
  under it.
- **Latched per hit:** each hit is built whole at its edge — knob moves (except `level`) and
  velocity changes affect only later hits.
- A summed voice-buffer trigger means a second key pressed while another is held does not
  retrigger.
- Block-size independent.

## Node UI
Standard controls: drag fields in ms for the decays (the UI ranges differ from the engine clamps
— travel outside them does nothing); `tone` drag labelled "tone (stack base)" 200…1600 Hz;
`tune` drag "%.1f st"; `level` slider 0…1.

## Persistence
All parameters are saved. Sounding hits are runtime-only.

## Reconstruction notes
- Reference builds each hit whole: naive square waves (sign of a sine) summed, a 4th-order
  Butterworth high-pass, exponential envelope.
- Invariants pinned by tests: the output is high-passed; closed is far shorter than open; a closed
  hit chokes a ringing open hit; `tone` is clamped to 200…1600 and lower `tone` is spectrally
  flatter above 7 kHz; velocity scales linearly; ≤ 0 velocity is silence.
