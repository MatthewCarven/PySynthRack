# `ring_mod` — Ring Mod
> Ring modulator: multiplies the input by an external audio carrier or an internal 1 V/oct-swept sine, with dry/wet mix.

| Property | Value |
|---|---|
| Category | Effects |
| Reference class | `RingMod` — `src/pysynthrack/modules/ring_mod.py` |
| Reference renderer | `_render_ring_mod` — `src/pysynthrack/audio/renderers/colour.py` |
| Polyphony | Voice-aware on `in` (output takes `in`'s layout; the internal carrier keeps a phase per row). `carrier` and `freq_cv`: mono is shared; a voice buffer with `in`'s row count is per row; any other row count (including a voice buffer into a mono `in`) is summed to mono and shared |
| Channels | Mono |
| Latency | None |
| External resources | None |

## What it does
Multiplies two signals so only their sum and difference frequencies remain —
bells, gongs, robot voices, clangorous metal. Patch a second oscillator into
`carrier` for classic two-oscillator ring mod, or leave it empty and dial the
internal sine with `freq`.

## Inputs
| Port | Kind | Meaning, range & units | When unpatched |
|---|---|---|---|
| `in` | audio | Signal to modulate. | Output is silence (mono). |
| `carrier` | audio | External carrier, multiplied sample by sample with `in`. While patched, `freq` and `freq_cv` are ignored and the internal sine pauses (keeps its phase). | The internal sine is the carrier. |
| `freq_cv` | cv | Internal-carrier pitch, per sample: `f[n] = clamp(freq, 1, 5000) · 2^(freq_cv_depth · cv[n])` (the modulated value is not clamped). Ignored while `carrier` is patched. | `f = clamp(freq, 1, 5000)`. |

## Outputs
| Port | Kind | What it carries (range & units) |
|---|---|---|
| `out` | audio | `(1 − mix) · in + mix · (in · carrier)`. |

## Parameters
| Key | Type | Default | Range / options | Unit | What it does |
|---|---|---|---|---|---|
| `freq` | float | `440.0` | 1…5000 (UI and engine clamp) | Hz | Internal sine frequency. Below ~30 Hz it is tremolo/growl; higher throws the sidebands wide. |
| `freq_cv_depth` | float | `1.0` | UI 0…4 | octaves per CV unit | Scales `freq_cv`; 0 disables it (frequency exactly `freq`). |
| `mix` | float | `1.0` | 0…1 (engine clamps) | — | Dry/wet. 0 = the input itself. |

## Behaviour
- The internal carrier is a unit-amplitude sine; a fresh module (or a change
  of `in`'s row count) starts every row at phase 0, so the first sample is 0.
  Its phase free-runs across blocks and Stop/Start and is never reset by notes.
- **Neutral:** `mix` 0 returns the input bit for bit and does not advance the
  internal carrier's phase.
- External-carrier and dry paths are block-size exact; the internal sine
  matches across block sizes to within ~1e-6.
- Non-finite `freq_cv` poisons that row's internal phase permanently (the
  oscillator family's flagged behaviour); non-finite audio passes through.

## Node UI
Drag for `freq` (`%.1f Hz`) and `freq_cv_depth` (`oct/unit`); slider for
`mix`.

## Persistence
All parameters are saved. Carrier phases are runtime-only.

## Reconstruction notes
- Reference: plain sample multiplication; internal carrier = per-sample phase
  integration of the instantaneous frequency.
- Pinned: `mix` 0 bit-exact and does not advance the carrier; internal carrier
  is a sine at `freq`; `out = in × carrier` with an external carrier; sum and
  difference bands; `freq_cv` +1 = one octave up; depth 0 disables; external
  carrier overrides `freq`; mix blends; single row = mono; rows independent;
  block-size independence; extremes finite.
