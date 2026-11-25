# `pitch_shifter` — Pitch Shifter
> Time-preserving granular pitch shifter with formant preservation, shimmer feedback, a harmony voice and a stereo mode.

| Property | Value |
|---|---|
| Category | Effects |
| Reference class | `PitchShifter` — `src/pysynthrack/modules/pitch_shifter.py` |
| Reference renderer | `_render_pitch_shifter` — `src/pysynthrack/audio/renderers/pitch_time.py` |
| Polyphony | Voice-aware on `in` (layout-deciding): one independent engine per row. `pitch_cv`: mono or 1-row → shared; same row count → per row; any other row count → the mean of its rows, shared; with mono `in`, a voice-buffer CV is averaged. Stereo mode: `in` and `in_r` pair row for row when their layouts match exactly; otherwise each voice-buffer side is summed to mono first |
| Channels | Mono in → `out`, plus `out_l` / `out_r` (harmony spread). Stereo mode while `in_r` is cabled: `out` = `out_l` = the `in` side, `out_r` = the `in_r` side |
| Latency | About 2 grains (≈ 1.6 at +12 st, ≈ 3 at −12 st), a whole number of blocks: 4608 samples (≈ 104 ms) at the defaults, 44.1 kHz, 512-frame blocks; depends on `grain_size`, `overlap`, the shift and the block length (Behaviour). The dry is delayed to match — with a flaw (Behaviour) |
| External resources | None |

## What it does
Shifts pitch while duration and tempo stay put — transpose a held note, a
loop or live playing without it speeding up. Overlapping grains are
re-spaced and resampled; each join is placed where the waveform lines up
best, so tonal material stays clean. `formant_preserve` keeps a voice's
vowel; `feedback` re-shifts the output every lap (an octave cascade at +12);
`harmony` adds a second interval, which `spread` pans against the main
voice. A stereo pair shifts as one, so left and right never drift apart.

## Inputs
| Port | Kind | Meaning, range & units | When unpatched |
|---|---|---|---|
| `in` | audio | Signal to shift; the left side in stereo mode. | Mono mode: all outputs silent. Stereo mode: the left side is silence. |
| `in_r` | audio | Right side. A cable here selects stereo mode. | Mono mode. |
| `pitch_cv` | cv | Adds `cv_depth · cv` semitones, read once per block as the block mean (per row); moves the harmony voice too. A non-finite mean reads as 0. | No modulation. |

## Outputs
| Port | Kind | What it carries (range & units) |
|---|---|---|
| `out` | audio | Mono mode: (main + harmony) blended with the dry by `mix`. Stereo mode: the `in` side. |
| `out_l` | audio | Mono mode, harmony on and `spread` > 0: (1 − mix) · dry + mix · (main + (1 − spread) · harmony); otherwise identical to `out`. Stereo mode: the `in` side. |
| `out_r` | audio | Mono mode, harmony on and `spread` > 0: (1 − mix) · dry + mix · ((1 − spread) · main + harmony); otherwise identical to `out`. Stereo mode: the `in_r` side. |

## Parameters
| Key | Type | Default | Range / options | Unit | What it does |
|---|---|---|---|---|---|
| `semitones` | float | `0.0` | UI −24…24; not clamped (the total is clamped to ±36 st) | st | Main transpose. |
| `cents` | float | `0.0` | UI −100…100; not clamped | cents | Fine transpose, added to `semitones`. |
| `cv_depth` | float | `12.0` | UI 0…48; not clamped | st per CV unit | Scales `pitch_cv`; 12 = 1 V/oct. |
| `mix` | float | `1.0` | UI 0…1; engine clamps 0…1 | — | out = (1 − mix) · dry + mix · wet; dry = the raw input delayed by the wet latency. |
| `grain_size` | float | `50.0` | UI 10…200; engine floors at 8 samples | ms | Grain length; the floor of the working grain (deep bass grows it). A change restarts the engine. |
| `overlap` | int | `2` | UI 2…4; engine clamps 2…4 | grains | Grains overlapping at once (smoother, denser). A change restarts the engine. |
| `formant_preserve` | bool | `false` | `false`, `true` | — | Keep the spectral envelope (timbre) in place while the pitch moves. |
| `feedback` | float | `0.0` | UI 0…0.9; engine clamps 0…0.9 | — | Shimmer: the previous block's main wet, low-passed at 6 kHz and soft-limited, × feedback, is added to the shifter's input. |
| `harmony` | float | `0.0` | UI −24…24; engine clamps −24…24 | st | Second voice's interval from the input (not added to `semitones`), plus the same pitch CV. |
| `harmony_level` | float | `0.0` | UI 0…1; engine clamps 0…1 | × | Harmony level; 0 = off and its engine discarded (raising it starts a fresh one). |
| `spread` | float | `0.0` | UI 0…1; engine clamps 0…1 | — | Mono mode with a harmony: far-channel fade (main → L, harmony → R); the dry stays centred. Inert without a harmony and in stereo mode. |

## Behaviour
- **Shift.** r = 2^(clamp(`semitones` + `cents`/100 + `cv_depth` · cv, −36, 36)/12),
  constant within a block. Duration is preserved; steady tones land within
  about a cent; output level stays steady on a held tone.
- **Start-up and latency.** Silent until enough input has arrived; then
  latency = B · (⌈R / B⌉ − 1) samples, with G = grain length in samples,
  B = block length, r = the shift at start-up, H = ⌊G / `overlap`⌋,
  s = max(1, ⌊H / 2⌋), k = ⌈max(G, r · B + 2) / H⌉ and
  R = round((k − 1) · H / r) + s + G + 2 (examples at 44.1 kHz / 512:
  defaults → 4608, 20 ms → 1536, 100 ms → 7680, 100 ms with `overlap` 4 →
  9216, +12 st → 3584, −12 st → 6656). The latency stays fixed while the
  shift is constant.
- **Deep bass.** The input period is tracked (25–800 Hz, re-estimated every
  2048 input samples); while the grain holds fewer than 2.5 periods it grows
  to 2.5 periods (max 150 ms; `grain_size` is the floor; 20 % hysteresis),
  crossfading to the longer grain within one block (no gap).
- **Formant preserve.** The input's spectral envelope (re-estimated every
  block from the last 1024 input samples) is taken off before the shift and
  put back after it, using the envelope from about one grain earlier, so the
  vowel/timbre stays put while the pitch moves; the result is limited to 4×
  the input block's RMS. Nothing is re-coloured before the wet first sounds.
- **Shimmer** loop length is one block plus the latency; the dry and the
  harmony always hear the raw input, never the loop.
- **Dry alignment.** The dry delay is the engine's latency estimate, which is
  right only while the shift has stayed constant since the engine started.
  After a mid-stream shift change (knob or `pitch_cv`) the reference's dry
  delay goes wrong — pinned at about 0.44 s after a rise, 0 after a fall — so
  a partial `mix` slaps back. A port should keep the dry aligned (flagged).
- **Engine restart** (silent for one latency): a change of row layout,
  `grain_size` or `overlap`, or cabling / uncabling `in_r`.
- **Stereo mode.** One splice decision for both sides per row (the deeper side
  decides a regrain), so the sides share every grain and delay; the same
  signal on both sides gives the mono render (to last-bit rounding). The
  harmony is added to each side.
- **Neutrals.** At shift 0 the wet is the input delayed by the latency (very
  close, not bit-exact). `feedback`, `harmony_level` and `spread` at 0 render
  bit-identically to their absence; `mix` 0 outputs only the delayed dry.

## Node UI
Standard controls: sliders for `semitones` and `harmony` (±24 st),
`cents` (±100 ct), `mix`, `harmony_level`, `feedback` (0–0.9, labelled
"feedback (shimmer)") and `spread` (labelled "spread (L main / R harmony)");
drags for `cv_depth` (0–48 st/unit) and `grain_size` (10–200 ms); an integer
slider for `overlap` (2–4); a checkbox for `formant_preserve`.

## Persistence
All parameters are saved. Engines, grown grains, envelope state and the
feedback loop are runtime-only.

## Reconstruction notes
- Reference: WSOLA time-stretch (Hann grains, splice search within half a hop)
  plus linear-interpolated resampling by r; order-24 LPC whitening and
  re-colouring; autocorrelation period tracker.
- Invariants pinned by tests: octave up/down and fifth within 3 %; sub-cent
  on sines; steady level on a held tone; one row ≡ mono; `overlap` 1 ≡ 2 and
  8 ≡ 4; explicit zero shimmer/harmony/spread ≡ absent; `spread` 0 → pair ≡
  `out`, 1 → hard pan with the dry centred; stereo same-signal ≈ mono; only
  `in_r` cabled → silent left.
