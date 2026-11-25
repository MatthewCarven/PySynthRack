# `filter` — Filter
> Resonant 2-pole lowpass / highpass / bandpass filter with CV-swept cutoff and resonance.

| Property | Value |
|---|---|
| Category | Filters & EQ |
| Reference class | `Filter` — `src/pysynthrack/modules/filter.py` |
| Reference renderer | `_render_filter` — `src/pysynthrack/audio/renderers/eq_filter.py` |
| Polyphony | Voice-aware on `in` (layout-deciding): a voice buffer of N rows gets N independent filters (no state shared between rows); a mono input gets one filter. A CV with the same row count as `in` is read per row; a mono or one-row CV, or one with a different row count, is averaged over its rows and the block and shared (never an error) |
| Channels | Mono |
| Latency | None |
| External resources | None |

## What it does
The classic subtractive-synth filter: a 12 dB/octave (2-pole) resonant filter
in lowpass, highpass or bandpass mode. Sweep the cutoff with an envelope or LFO
for the "wow" sweep; add resonance for a whistling peak at the cutoff.

## Inputs
| Port | Kind | Meaning, range & units | When unpatched |
|---|---|---|---|
| `in` | audio | Signal to filter. | Output is silence. |
| `cutoff_cv` | cv | Moves the cutoff exponentially: `cutoff_eff = cutoff · 2^(cv_depth · cv)` — 1 CV unit = `cv_depth` octaves (1 V/oct at the default). | Cutoff is exactly `cutoff`. |
| `resonance_cv` | cv | Moves the Q exponentially: `Q_eff = resonance · 2^(res_cv_depth · cv)` — +1 doubles the Q, −1 halves it at the default depth. | Q is exactly `resonance`. |

## Outputs
| Port | Kind | What it carries (range & units) |
|---|---|---|
| `out` | audio | The filtered signal; same voice layout as `in` (mono in → mono out, N rows in → N rows out). |

## Parameters
| Key | Type | Default | Range / options | Unit | What it does |
|---|---|---|---|---|---|
| `mode` | enum | `"lowpass"` | `"lowpass"`, `"highpass"`, `"bandpass"` | — | Response shape. Any other value passes the input through unchanged. |
| `cutoff` | float | `1000.0` | UI 20…20000; engine clamps the effective value (after CV) to 20…0.45·fs | Hz | Corner frequency (centre frequency in bandpass). |
| `resonance` | float | `0.707` | UI 0.1…15; engine clamps the effective Q to 0.1…20 | Q | Peak sharpness. 0.707 = flat (Butterworth, no peak); higher values add a resonant peak at the cutoff. |
| `cv_depth` | float | `1.0` | UI 0…4; engine unclamped | octaves per CV unit | Scales `cutoff_cv`. 0 disables the input without unpatching it. |
| `res_cv_depth` | float | `1.0` | UI 0…4; engine unclamped | Q doublings per CV unit | Scales `resonance_cv`. 0 disables the input; at 0 the Q is exactly `resonance`. |

## Behaviour
- Response: standard 2-pole shapes — lowpass and highpass have unity passband
  gain; **bandpass peak gain equals Q** (quieter than the input at low Q,
  louder at high Q).
- Both CVs are read **once per block** as the block's average, so modulation
  steps at block boundaries; the filter cannot be swept at audio rate.
- The clamps apply after the CV is added, so a runaway CV pins the cutoff or
  Q at a rail; the filter never becomes unstable. The CV exponent is also
  limited to ±64 octaves/doublings before use.
- A non-finite (NaN/inf) block average on either CV is treated as 0 (no
  modulation).
- Voice handling of the CVs: a CV whose row count matches a voice-buffer `in`
  gives each row its own cutoff / Q (its own block mean); a mono CV applies the
  same value to every row. If `in` is mono, or the CV's row count differs from
  `in`'s (e.g. a 4-row `chord` CV on 16-row audio), that CV is averaged over all
  its rows (idle rows included) and the block, and the one value is shared.
- Each voice slot keeps its own filter memory, so per-voice envelopes sweep
  their own filters without bleeding into other voices. Parameter edits take
  effect at the next block without resetting the filter memory.

## Node UI
Standard parameter controls only (a dropdown for `mode`, drag/slider fields
for the numbers).

## Persistence
All parameters above are saved in the patch. Filter memory is runtime-only.

## Reconstruction notes
- Reference uses RBJ "Audio EQ Cookbook" biquads (bandpass = the
  constant-skirt-gain variant, peak gain = Q).
- Invariants pinned by tests: a voice-buffer input with one active row matches
  the mono path; `res_cv_depth = 0` (or `resonance_cv` unpatched) gives
  exactly the `resonance` Q; a constant CV gives the same result at any block
  size.
- Block-rate CV is a property of the reference; a per-sample implementation
  would sweep more smoothly (an audible, if small, deviation).
