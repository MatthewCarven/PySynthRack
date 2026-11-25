# `vocoder` — Vocoder
> Channel vocoder: the modulator's band envelopes gate the carrier's matching bands, plus a noise path for sibilants.

| Property | Value |
|---|---|
| Category | Effects |
| Reference class | `Vocoder` — `src/pysynthrack/modules/vocoder.py` |
| Reference renderer | `_render_vocoder` — `src/pysynthrack/audio/renderers/spectral.py` |
| Polyphony | Mono: voice buffers on `mod` and `carrier` are each summed to one signal first, independently, so differing row counts never interact |
| Channels | Mono |
| Latency | None |
| External resources | None |

## What it does
Makes the carrier (usually a synth) speak with the modulator's (usually a
voice's) spectral envelope. Both signals are split into the same `bands`
log-spaced bands; each modulator band's envelope becomes the gain of the
matching carrier band, and the bands are summed. The output's pitch is the
carrier's — play a chord and the voice speaks in harmony. A hiss path gates
high-passed noise with the modulator's high-frequency envelope so
consonants (s, t, k) come through.

## Inputs
| Port | Kind | Meaning, range & units | When unpatched |
|---|---|---|---|
| `mod` | audio | The modulator — whose band envelopes are measured. | Read as silence: every band and the hiss stay closed (silence at `mix` 1; the dry carrier still passes at `1 − mix`). |
| `carrier` | audio | The carrier — the signal that is shaped. | The output is silence at any `mix`; the module's state does not advance. |

## Outputs
| Port | Kind | What it carries (range & units) |
|---|---|---|
| `out` | audio | `(1 − mix) · carrier + mix · wet`. |

## Parameters
| Key | Type | Default | Range / options | Unit | What it does |
|---|---|---|---|---|---|
| `bands` | int | `16` | `8`, `12`, `16`, `24`; other values snap to the nearest (ties to the smaller) | bands | Band count: fewer = lo-fi robot, more = clearer speech. A change resets every filter, follower and the noise sequence. |
| `freq_lo` | float | `120.0` | 50…500 | Hz | Centre of the lowest band. |
| `freq_hi` | float | `7500.0` | 2000…12000 (engine also caps at 0.45·fs) | Hz | Centre of the highest band. |
| `width` | float | `1.0` | 0.3…3 | × band spacing | Bandwidth as a multiple of the adjacent-band spacing: 1 = neighbours meet at their −3 dB points; < 1 leaves gaps (precise, robotic); > 1 overlaps (smeared, soft). |
| `attack` | float | `4.0` | 0.1…100 | ms | Follower attack time constant. Fast catches consonant onsets. |
| `release` | float | `60.0` | 1…500 | ms | Follower release time constant. Long blurs words into a pad. |
| `hiss` | float | `0.4` | 0…1 | — | Level of the sibilance noise path. 0 = off. |
| `gain` | float | `1.0` | 0…4 | × | Wet makeup gain (bands and hiss); never touches the dry carrier. |
| `mix` | float | `1.0` | 0…1 | — | Dry carrier ↔ vocoded. 0 = the carrier, sample for sample. |

Each range is both the UI range and the engine clamp.

## Behaviour
- **Bands.** Centres `f_k = freq_lo · (freq_hi/freq_lo)^(k/(N − 1))`,
  k = 0…N−1. Each band (identical in both banks) is a 2-pole band-pass
  with 0 dB gain at `f_k` and `Q = 1 / (2·sinh(ln 2 / 2 · bw))`,
  `bw = width · log2(freq_hi/freq_lo) / (N − 1)` octaves, Q clamped
  0.5…40 (one Q for all bands; 3.6 at the defaults).
- **Followers.** Per band, on the rectified modulator band:
  `level += c · (|band| − level)`, c = the attack coefficient while
  `|band| > level`, else the release coefficient; coefficient
  `1 − e^(−1/(T·fs))` for time constant T. Levels start at 0.
- **Hiss.** Modulator → 2-pole high-pass at a fixed 5 kHz (Q 0.707) → a
  follower with the same attack/release → gates white noise (uniform ±1)
  through the same high-pass: `hiss · env_hiss · noise_hp`.
- `wet = gain · (Σ_k carrier_band_k · env_k + hiss · env_hiss · noise_hp)`.
- Parameters are read once per block; edits other than `bands` keep all
  filter and follower memory. Everything keeps running at `mix` 0, so
  raising `mix` never starts from stale state.
- Exactly block-size independent.

## Node UI
Standard controls: a dropdown for `bands` (8 / 12 / 16 / 24), drag fields
for `freq_lo`, `freq_hi` (Hz), `attack` and `release` (ms), sliders for
`width`, `hiss`, `gain` (0…4) and `mix`.

## Persistence
All parameters above are saved in the patch. After a dropdown edit `bands`
is saved as a string (`"8"`…`"24"`); a reader must accept a number or a
numeric string. Filter memory, follower levels and the noise stream are
runtime-only.

## Reconstruction notes
- Reference: RBJ constant-0 dB-peak band-pass and RBJ high-pass biquads;
  asymmetric one-pole followers on the rectified band signals.
- The hiss noise is seeded from the module id (two vocoders differ; a
  `bands` change restarts it); exact samples are specific to the reference.
- Invariants pinned by tests: `mix` 0 = the carrier bit-exact (even with
  `hiss` 1, `gain` 4); no modulator → |out| < 1e-6 (`hiss` 0); a mid-band
  tone passes its own band ≥ 4× more than a band 8 away; `gain` is linear;
  `bands` snap 13 → 12, 100 → 24, 1 → 8, `"16"` → 16; bit-identical at
  block sizes 512 / 4096 / 160; a 1-row voice buffer = mono.
