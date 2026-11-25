# `resampler` — Resampler
> Varispeed (tape-style) pitch shifter: pitch and speed move together; looping buffer, glide, stereo detune, tape-stop brake.

| Property | Value |
|---|---|
| Category | Effects |
| Reference class | `Resampler` — `src/pysynthrack/modules/resampler.py` |
| Reference renderer | `_render_resampler` — `src/pysynthrack/audio/renderers/pitch_time.py` |
| Polyphony | Voice-aware on `in` (layout-deciding): each row gets its own buffer and read heads. `pitch_cv`: mono or 1-row → shared by every row; same row count → per row; any other row count → the mean of its rows, shared; with mono `in`, a voice-buffer `pitch_cv` is averaged. `brake`: one transport for all rows (see the input) |
| Channels | Mono in; `out` = centre pitch; `out_l` / `out_r` = a detuned pair while `spread` > 0, otherwise copies of `out` |
| Latency | ⌊W/2⌋ − B samples, B = the block length, W = max(⌊window · fs / 1000⌋, 4 · B, 8) — about half the window minus one block: 3898 samples (≈ 88 ms) at the defaults, 44.1 kHz, 512-frame blocks. The dry tap has the same delay |
| External resources | None |

## What it does
Transposes by reading a short looping buffer of recent input faster or
slower, like a turntable: pitch up and it also plays faster. To keep running
forever on a live signal, the read head loops within `window` ms, jumping
back under an equal-power crossfade at each loop seam (a faint
granular-repeat texture on big shifts); at unity it is a pure delay. `glide`
gives portamento, `spread` a detuned stereo pair, and the brake a real
tape-stop and spin-up.

## Inputs
| Port | Kind | Meaning, range & units | When unpatched |
|---|---|---|---|
| `in` | audio | Signal to transpose. | All outputs silent; buffers and heads are left as they were, so reconnecting resumes without a jump. |
| `pitch_cv` | cv | Adds `cv_depth · cv` semitones, per sample. Not sanitised: one NaN sample makes the output NaN until the module is reset (flagged). | No modulation. |
| `brake` | gate | Engages the brake per sample, ORed with the `brake` parameter. High = ≥ 0.5 (not > 0.5); a voice buffer engages when any row is high (its highest row, not the sum). | Only the parameter brakes. |

## Outputs
| Port | Kind | What it carries (range & units) |
|---|---|---|
| `out` | audio | The resampled signal at the centre pitch, blended with the dry by `mix`; same layout as `in`. |
| `out_l` | audio | The same read `spread`/2 cents flat, off its own head; identical to `out` while `spread` ≤ 0. |
| `out_r` | audio | The same read `spread`/2 cents sharp; identical to `out` while `spread` ≤ 0. |

## Parameters
| Key | Type | Default | Range / options | Unit | What it does |
|---|---|---|---|---|---|
| `semitones` | float | `0.0` | UI −24…24; engine does not clamp (the total is clamped, below) | st | Coarse transpose. |
| `cents` | float | `0.0` | UI −100…100; not clamped | cents | Fine transpose, added to `semitones` (+200 ct ≡ +2 st exactly). |
| `cv_depth` | float | `12.0` | UI 0…48; not clamped | st per CV unit | Scales `pitch_cv`; 12 = 1 V/oct. |
| `glide` | float | `0.0` | UI 0…5; not clamped; ≤ 0 = instant | s | One-pole smoothing of the total semitone value, time constant `glide` (≈ 63 % of a jump after `glide` s); smooths knob and CV moves alike. |
| `mix` | float | `1.0` | UI 0…1; engine clamps 0…1 | — | out = mix · wet + (1 − mix) · dry; the dry is the input at the unity-pitch delay, so blends are coherent. |
| `window` | float | `200.0` | UI 20…2000; engine clamps 20…2000, then floors at 4 blocks | ms | Loop length W: sets the latency (≈ W/2) and the seam rate (shorter = tighter but more granular). |
| `antialias` | bool | `false` | `false`, `true` | — | On: up-shifting channels read a low-passed copy of the input so content past Nyquist does not fold. Unity, down-shifts and the dry are untouched. |
| `spread` | float | `0.0` | UI 0…50; not clamped; ≤ 0 = off | cents | Detune pair: `out_l` at st − spread/200 st, `out_r` at st + spread/200 st. |
| `brake` | bool | `false` | `false`, `true` | — | Tape-stop switch, ORed with the gate. |
| `brake_time` | float | `0.5` | UI 0…5; not clamped | s | Full speed → stopped. ≤ 1/fs stops within one sample. |
| `spinup_time` | float | `0.25` | UI 0…5; not clamped | s | Stopped → full speed after release. |

## Behaviour
- **Ratio**, per sample and row: r = 2^(clamp(st_glided, −60, 60) / 12) ×
  brake speed, with st = `semitones` + `cents`/100 + `cv_depth` · cv. The
  head advances r input samples per output sample; reads are interpolated
  and exact at whole-sample positions, so unity is a bit-exact delay.
- **Loop seams.** The head starts ⌊W/2⌋ behind the newest sample. When a
  non-unity ratio drifts it into a guard band near either end of the loop
  (≈ 6 % of W; at least 8 ms + 8 samples and a block + 8 samples; at most
  W/3), it jumps half the loop back toward the centre under an equal-power
  crossfade of ≈ 8 ms (shorter when an extreme ratio leaves less runway). A
  fade carries across blocks. At unity no jump happens.
- **Brake.** A speed s ∈ [0, 1] (1 = full): engaged, s falls by
  1 / max(brake_time · fs, 1) per sample; released, it rises by
  1 / max(spinup_time · fs, 1); a change mid-ramp continues from the current
  s (linear in speed). s multiplies every row's and channel's ratio. At s = 0
  the head stands still and the wet holds the value under it (a near-constant
  level that re-settles under a seam crossfade as the loop laps the head);
  the dry keeps playing. Released and fully recovered, the brake has no effect.
- **Antialias** (on): every channel whose ratio exceeds 1 in a block reads the
  input through an 8th-order Butterworth low-pass at fc = (fs/2) ·
  clamp(0.85 / r_max, 0.05, 0.98), r_max = the block's highest ratio over all
  channels (≥ 1), set once per block. Switching it on mid-stream does not
  drop out.
- **Spread.** Raising `spread` starts the pair's heads aligned with the
  centre head (no dropout); they then drift and loop independently
  (decorrelated L/R). Back at ≤ 0 the pair is discarded.
- **Window change** while running rebuilds the buffer keeping the newest
  audio; each head keeps its delay (clamped into the new loop), so a unity
  passthrough continues bit-exactly at its old latency; a seam fade in flight
  is dropped; the pair re-aligns to the centre.
- **Full reset** (buffers zeroed, heads at ⌊W/2⌋, glide memory 0, brake at full
  speed): the first block, a change of `in` layout, or a change of W caused by
  the block size or sample rate. The output is silent for one latency after.
- **Exact neutrals.** Unity ratio (st = 0, brake recovered) → `out` = `in`
  delayed by the latency, bit-exact. `mix` 0 → that same delayed dry, even
  when pitched. `mix` 0.5 at unity equals `mix` 1 bit-exact.

## Node UI
Standard controls: sliders for `semitones` (±24 st), `cents` (±100 ct) and
`mix`; drags for `cv_depth` (0–48 st/unit), `glide` (0–5 s), `window`
(20–2000 ms), `spread` (0–50 ct), `brake_time` and `spinup_time` (0–5 s);
checkboxes for `antialias` and `brake`.

## Persistence
All parameters are saved. Buffers, heads, glide memory, brake speed and
seam fades are runtime-only.

## Reconstruction notes
- Reference reads with 4-point cubic Hermite (Catmull-Rom) interpolation.
- Invariants pinned by tests: unity = bit-exact delay of ⌊W/2⌋ − B; ±12 st
  doubles/halves the pitch; cents ≡ semitones; a constant CV ≡ static
  semitones; one voice row ≡ mono (through seams, brake, spread and
  antialias too); `mix` clamps; `window` clamps and floors; window changes
  keep the unity passthrough; brake off is a no-op; a constant-high gate ≡
  the parameter; `out` unchanged by `spread`; antialias inert at unity and
  pitch-down.
- The latency depends on the block length; matching the reference's timing
  means reproducing ⌊W/2⌋ − B.
