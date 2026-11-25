# `snare_drum` — Snare Drum
> Snare: two decaying head modes (~185 / 330 Hz) under band-passed wire noise, balanced by `snappy`.

| Property | Value |
|---|---|
| Category | Sources |
| Reference class | `SnareDrum` — `src/pysynthrack/modules/drums.py` |
| Reference renderer | `_render_snare` — `src/pysynthrack/audio/renderers/physical.py` |
| Polyphony | Mono (one drum). A voice-buffer `trigger` is summed over its slots before edge detection; a voice-buffer `vel` collapses to its loudest slot at the edge sample (each input on its own, so slot counts never interact) |
| Channels | Mono |
| Latency | None — a hit starts on its edge sample |
| External resources | None |

## What it does
A synthesized snare. Each trigger builds one complete hit from a shell layer (two sine modes at
the drum head's resonances) and a wire layer (band-limited noise), each with its own decay;
`snappy` crossfades between them. `vel` gives accents and ghost notes.

## Inputs
| Port | Kind | Meaning, range & units | When unpatched |
|---|---|---|---|
| `trigger` | gate | Each rising edge (crossing above 0.5) fires a complete hit. | No hits (a sounding hit plays out). |
| `vel` | cv | Hit level `max(0, vel)` from the edge sample, latched; scales the whole hit linearly. Above 1 is honoured; ≤ 0 is a silent hit (it still fades out the sounding hit). | 1. |

## Outputs
| Port | Kind | What it carries (range & units) |
|---|---|---|
| `out` | audio | The snare × `level`. Before `level` a velocity-1 hit peaks at ≈ 0.6–0.9 (≈ 0.86 all shell, ≈ 0.64 at `snappy` 0.5, ≈ 0.73 all wires). |

## Parameters
| Key | Type | Default | Range / options | Unit | What it does |
|---|---|---|---|---|---|
| `tone_decay` | float | `120.0` | UI 10…500; engine clamps 20…500 | ms | t60 of the head modes (shell). |
| `noise_decay` | float | `200.0` | UI 20…1500; engine clamps 20…1000 | ms | t60 of the wire noise. |
| `snappy` | float | `0.5` | 0…1 | — | Layer balance: `out = (1 − snappy)·shell + snappy·wires`; 0 = all shell, 1 = all wires. |
| `tune` | float | `0.0` | −12…12 | st | Shifts the head modes; the noise band does not move. |
| `level` | float | `0.7` | UI 0…1; engine applies it unclamped | × (linear) | Output level; acts live, also on a hit already sounding. |

## Behaviour
- **Shell:** `0.6·sin(2π·185k·t) + 0.4·sin(2π·330k·t)`, `k = 2^(tune/12)`, both starting at phase
  0, × `e^(−t·ln(1000)/tone_decay)`.
- **Wires:** white noise band-passed 800 Hz…8 kHz (upper edge capped at 0.45·sample-rate),
  normalised to peak 1, × `e^(−t·ln(1000)/noise_decay)`.
- The hit stops after `max(tone_decay, noise_decay)·4/3` (envelopes ≈ −80 dB).
- **Latched per hit:** each hit is built whole at its edge — knob moves (except `level`) and
  velocity changes affect only later hits.
- **Retrigger:** a new hit fades the sounding one out linearly over 2 ms while the new one starts,
  so rapid triggers never click.
- A summed voice-buffer `trigger` means a second key pressed while another is held does not
  retrigger.
- **Determinism:** the wire noise is seeded per (module, hit count): renders repeat exactly and are
  block-size independent.

## Node UI
Standard controls: drag fields in ms for the decays (the UI ranges are wider than the engine
clamps — the extra travel does nothing); `tune` drag "%.1f st"; `snappy`, `level` sliders 0…1.

## Persistence
All parameters are saved. Sounding hits and the hit counter are runtime-only.

## Reconstruction notes
- Reference builds each hit whole: two enveloped sines plus white noise through a 2nd-order
  Butterworth band-pass, exponential envelopes.
- Invariants pinned by tests: head modes land at 185 / 330 Hz; `snappy` moves energy between shell
  and wires; the wires are band-limited; velocity scales the hit linearly; deterministic; block-size
  independent.
