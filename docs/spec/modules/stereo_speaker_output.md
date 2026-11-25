# `stereo_speaker_output` — Stereo Speaker Output
> Stereo master-bus sink: equal-power pan for a mono source; balance and mid/side width for a stereo pair.

| Property | Value |
|---|---|
| Category | Outputs |
| Reference class | `StereoSpeakerOutput` — `src/pysynthrack/modules/output.py` |
| Reference renderer | none of its own — drained by the engine's speaker pass (`src/pysynthrack/audio/numpy_backend.py`) |
| Polyphony | Mono sink: voice-buffer audio inputs are summed over their slots; voice-buffer `pan_cv` / `width_cv` are averaged over their slots (idle ones included) — one global position and width, never per voice. Each input collapses on its own, so differing slot counts never interact |
| Channels | Stereo out. Mono mode (`in_r` not cabled) or stereo mode (`in_r` cabled) — see Behaviour |
| Latency | None |
| External resources | The engine's main audio output (the shared stereo master bus) |

## What it does
The sink with a place in the stereo field. A mono source in `in_l` alone is
placed by `pan` with an equal-power law, so a sweep keeps even loudness. A
stereo pair (`in_l` + `in_r`, e.g. straight off a chorus or reverb) gets `pan`
as a balance control and `width` as mid/side width (0 = mono, 1 = untouched,
2 = exaggerated); at the defaults the pair passes through bit-exactly. An LFO
on `pan_cv` is an autopan; a slow LFO on `width_cv` makes the image breathe.

## Inputs
| Port | Kind | Meaning, range & units | When unpatched |
|---|---|---|---|
| `in_l` | audio | Left side, or the only (mono) source; nominally ±1. | If `in_r` is cabled: the left side is silence (stereo mode). If neither is cabled: the sink is silent. |
| `in_r` | audio | Right side; nominally ±1. A cable here selects **stereo mode**, even if its source is silent. | Mono mode: `in_l` is panned; `width` and `width_cv` are ignored. |
| `pan_cv` | cv | Moves the pan per sample: `p = clamp(pan + cv_depth · cv, −1, 1)`. | Pan is exactly `clamp(pan, −1, 1)`. |
| `width_cv` | cv | Moves the width per sample (stereo mode only): `w = clamp(clamp(width, 0, 2) + cv_depth · cv, 0, 2)`. | Width is exactly `clamp(width, 0, 2)`. |

## Outputs
None.

## Parameters
| Key | Type | Default | Range / options | Unit | What it does |
|---|---|---|---|---|---|
| `gain` | float | `1.0` | UI 0…2; engine does not clamp | × (linear) | Output level, applied last (after pan/width). |
| `pan` | float | `0.0` | UI −1…1; engine clamps the effective value (after CV) to −1…1 | position | Mono mode: position (−1 hard left, 0 centre, +1 hard right). Stereo mode: balance. |
| `width` | float | `1.0` | UI 0…2; engine clamps to 0…2 (before and after CV) | × side level | Stereo mode: 0 collapses to mono, 1 leaves the pair untouched, 2 doubles the side. No effect in mono mode. |
| `cv_depth` | float | `1.0` | UI 0…2; engine does not clamp (negative inverts both CVs) | knob units per CV unit | Shared scale for `pan_cv` and `width_cv`. 0 disables both inputs without unpatching them. |

## Behaviour
- **Mode** is decided each block by whether a cable lands on `in_r`, not by
  its signal.
- **Mono mode:** `θ = (p + 1) · π/4`; `out_L = x · cos θ · gain`,
  `out_R = x · sin θ · gain`. Equal power — `out_L² + out_R² = (gain · x)²` at
  every position; centre is `x · √½` per side (−3 dB); ±1 is hard left/right.
- **Stereo mode:** width, then balance, then gain:
  - width: `M = (L + R)/2`, `S = (L − R)/2 · w`, `L' = M + S`, `R' = M − S`;
  - balance: `gL = cos(max(p, 0) · π/2)`, `gR = cos(max(−p, 0) · π/2)` — the
    near side stays at unity, the far side fades on a cosine taper (silent
    at ±1);
  - `out_L = L' · gL · gain`, `out_R = R' · gR · gain`.
- **Exact neutral setting:** stereo mode with `pan` 0, `width` 1, `gain` 1 and
  no active `width_cv` (unpatched, or `cv_depth` 0) passes the pair to the bus
  sample-for-sample: the width step is skipped exactly at width 1. An active
  `width_cv` always runs the width step, so even at an effective width of 1
  the result may differ from the input by float rounding.
- Both CVs act **per sample** (audio-rate panning works). The knobs are read
  once per block and are not smoothed.
- The CVs are not sanitised: a NaN CV sample yields a non-finite output
  sample, which the engine's bus scrub then zeroes — silencing that sample of
  the whole bus — and counts. (±inf just pins the position or width at its
  rail.)
- Output adds into the master bus with every other master-bus sink; the
  summed bus is then NaN/inf-scrubbed and hard-clipped to ±1 by the engine
  (engine §6.2).
- Stateless; block-size independent.

## Node UI
Standard parameter controls only: sliders for `pan` (−1…1), `width` (0…2) and
`gain` (0…2); a drag field for `cv_depth` (0…2, "per unit").

## Persistence
All four parameters are saved in the patch. No runtime state.

## Reconstruction notes
- Invariants pinned by tests: centre gives L = R at −3 dB; ±1 silences the far
  side; equal power at arbitrary pans; `width` is a no-op in mono mode; the
  defaults are bit-exact for a pair; balance leaves the near side
  bit-identical and scales the far side by `cos(p · π/2)`; width 0 gives
  L = R; width 2 doubles the side and keeps the mid; only `in_r` cabled gives
  a silent left; a constant CV equals the matching static knob; `cv_depth` 0
  is exactly the static knob; CVs pin at the rails; voice-buffer CVs average
  and voice-buffer audio sums; two sinks add; the bus clips at ±1; an uncabled sink is
  silent.
