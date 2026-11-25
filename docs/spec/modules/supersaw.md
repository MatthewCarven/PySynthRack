# `supersaw` — Supersaw
> Seven detuned band-limited saws per voice on the asymmetric JP-8000 detune table, with blend and equal-power stereo spread.

| Property | Value |
|---|---|
| Category | Sources |
| Reference class | `Supersaw` — `src/pysynthrack/modules/supersaw.py` |
| Reference renderer | `_render_supersaw` — `src/pysynthrack/audio/renderers/oscillators.py` |
| Polyphony | Voice-aware via `freq_cv`: a voice buffer there gives one independent 7-saw stack per row. With `freq_cv` mono/unpatched there is one stack, and a voice-buffer `amp_cv` fans it out to a voice buffer. A `freq_cv`/`amp_cv` row-count mismatch (neither of them 1 row) makes the render fail (engine-wide silence, §6.8); `detune_cv` mismatches are averaged (see its row) |
| Channels | Stereo out (`out_l`, `out_r`) from a mono source; identical at `spread` 0 |
| Latency | None |
| External resources | None |

## What it does
The trance "wall of saws": a centre saw plus six side saws detuned around it,
free-running at fixed pseudo-random start phases so the stack hovers rather
than buzzes. `blend` brings the sides up, `spread` fans them across the
stereo field, and a slow ramp into `detune_cv` is the classic riser.

## Inputs
| Port | Kind | Meaning, range & units | When unpatched |
|---|---|---|---|
| `freq_cv` | cv | Pitch, per sample, 1 octave per unit around `freq`: `f[n] = freq · 2^cv[n]` (no depth knob, not clamped). A voice buffer makes the module voice-aware. | Pitch is exactly `freq`. |
| `detune_cv` | cv | Block-rate: `detune_eff = clamp(detune + detune_cv_depth · mean(cv), 0, 1)` once per block. A voice buffer with the same row count as a voice-aware stack gives each row its own detune (per-row mean); any other layout (mono, a voice buffer on a mono stack, another row count) is averaged over rows and block into one value. Non-finite mean → 0. | `detune_eff = detune`. |
| `amp_cv` | cv | Linear multiplier on both outputs, per sample. No depth knob. | Level is `amp`. |

## Outputs
| Port | Kind | What it carries (range & units) |
|---|---|---|
| `out_l` | audio | Left mix of the stack × `amp` (× `amp_cv`). At `spread` 0 each output carries the stack at 1/√2 of its normalised level (a lone centre saw peaks ≈ 0.70·`amp`). Mono or a voice buffer. |
| `out_r` | audio | Right mix; bit-identical to `out_l` when `spread` is 0. |

## Parameters
| Key | Type | Default | Range / options | Unit | What it does |
|---|---|---|---|---|---|
| `freq` | float | `261.6256` | UI 20…4000; engine unclamped | Hz | Base pitch (C4 by default, so it tracks the pitch bus). |
| `detune` | float | `0.35` | 0…1 (engine clamps) | — | Stack width: saw i plays `f · 2^(o_i · 50 · detune_eff / 1200)`; the outer saws reach ±50 cents at 1. |
| `detune_cv_depth` | float | `1.0` | UI −2…2 | detune per CV unit | Scales `detune_cv`; negative tightens on a rising CV; 0 disables the input exactly. |
| `blend` | float | `0.75` | 0…1 (engine clamps) | — | Centre vs sides: side gains = `blend`, centre gain = `1 − blend/2`, all scaled by `1/√(Σ gain²)` so the level stays put. 0 = centre saw alone (detune then inaudible). |
| `spread` | float | `0.5` | 0…1 (engine clamps) | — | Stereo width; equal-power pan per saw: angle `θ_i = (π/4)·(1 + spread · p_i)`, L gain `cos θ_i`, R gain `sin θ_i`. |
| `amp` | float | `0.5` | UI 0…1; engine unclamped | linear | Output level. |

Saw order (flat → sharp), detune offsets `o_i` and pan positions `p_i`:

| Saw | 1 | 2 | 3 | 4 (centre) | 5 | 6 | 7 |
|---|---|---|---|---|---|---|---|
| o_i | −1.0 | −0.5716 | −0.1774 | 0.0 | 0.1810 | 0.5650 | 0.9766 |
| p_i | −1.0 | −0.6 | −0.2 | 0.0 | 0.2 | 0.6 | 1.0 |

## Behaviour
- Each saw is a PolyBLEP band-limited rising saw; the seven saws of a row are
  uncorrelated at any detune above 0, which the fixed normalisation assumes —
  so neither `blend` nor `detune` (knob or CV) pumps the level (±9 % wobble
  measured over detune 0.1…1).
- **Start phases:** fixed pseudo-random value per (row, saw), the same every
  time (patches recall exactly). Phases free-run across blocks and Stop/Start,
  never reset by notes; a change of row count re-seeds every phase (mono counts
  as one row, so mono ↔ a 1-row voice buffer keeps the phases). The first
  sample is one increment past the start phase.
- A detune change (knob or CV) is a slope change on continuing phases — no click.
- Idle rows of a voice-aware stack keep sounding at `freq · 2^(held cv)`; the
  downstream envelope/VCA silences them.
- Non-finite `freq_cv`: a NaN/inf sample poisons that row's phases
  permanently (flagged). Non-finite `detune_cv` is scrubbed (reads as 0).
- Block-size independent to ~1e-7 (ulp-level drift after a few seconds; not
  bit-exact — flagged as a porter note).

## Node UI
Sliders for `detune`, `blend`, `spread`, `amp` (`%.2f`); drags for `freq`
(`%.1f Hz`) and `detune_cv_depth` (`det/unit`).

## Persistence
All parameters are saved. Phases are runtime-only (re-seeded identically for
a fresh module).

## Reconstruction notes
- Reference: seven PolyBLEP saws per row, gains/pans as tabled above; the
  start phases come from the reference's seeded generator, so an exact match
  needs those values tabulated.
- Pinned: blend 0 = the centre saw alone; spread 0 → bit-identical outs;
  spread 1 decorrelates; RMS steady across blend; deterministic phases; a
  single voice row matches mono; rows independent; `detune_cv` unpatched,
  a zero cable, and depth 0 are bit-exact to the knob; depth 1 equals knob +
  block mean; clamped at 0 and 1; a voice source on a mono stack is averaged;
  64- vs 1024-sample blocks match exactly over 4096 samples (constant pitch,
  constant `detune_cv`) and within 1e-5 under a moving `freq_cv`.
