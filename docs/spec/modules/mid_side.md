# `mid_side` — Mid Side
> M/S encoder and decoder with a stereo-width control and a "bass mono" highpass on the side signal; all four views are live at once.

| Property | Value |
|---|---|
| Category | Routing & VCA |
| Reference class | `MidSide` — `src/pysynthrack/modules/mid_side.py` |
| Reference renderer | `_render_mid_side` — `src/pysynthrack/audio/renderers/cv_routing.py` |
| Polyphony | Mono. `in_l`, `in_r` and `width_cv` are each summed over their rows (the house collapse). All outputs are mono |
| Channels | Stereo in (`in_l`/`in_r`); out: an M/S pair (`mid`/`side`) and a stereo pair (`out_l`/`out_r`) |
| Latency | None |
| External resources | None |

## What it does
Feed a stereo pair in. `mid`/`side` is the encode, for processing each part
separately; `out_l`/`out_r` is the decode with a width control in between.
`width` 0 folds to mono and 2 is extra wide; an LFO into `width_cv` makes
the field breathe. `side_hp` keeps everything below a corner frequency dead
centre, the mastering "bass mono" move.

## Inputs
| Port | Kind | Meaning, range & units | When unpatched |
|---|---|---|---|
| `in_l` | audio | Left. | With only `in_r` patched, that input is the mid (see Behaviour). With both unpatched, every output is silent. |
| `in_r` | audio | Right. | With only `in_l` patched, likewise. |
| `width_cv` | cv | Added to `width` per sample, 1:1, no depth knob: `w[n] = clamp(width + cv[n], 0, 2)`. | `w = width`. |

## Outputs
| Port | Kind | What it carries (range & units) |
|---|---|---|
| `mid` | audio | `M = (L + R) / 2`. Never filtered. |
| `side` | audio | `S = (L − R) / 2`, after the `side_hp` highpass when that is on. Not scaled by width. |
| `out_l` | audio | `M + w · S` (S after `side_hp`). |
| `out_r` | audio | `M − w · S`. |

## Parameters
| Key | Type | Default | Range / options | Unit | What it does |
|---|---|---|---|---|---|
| `width` | float | `1.0` | 0…2 (UI slider and engine clamp; non-numeric → 1) | × side | Side gain in the decode. 0 = dual mono (`out_l = out_r = mid`), 1 = unity, 2 = side doubled. |
| `side_hp` | float | `0.0` | UI 0…500. Engine: ≤ 0 = off; any value above 0 is held to 20…500 | Hz | Bass-mono corner: a 12 dB/oct (2-pole, Q 0.707) highpass on the side signal only. 0 = off. |

## Behaviour
- **Neutral:** `width` 1, `side_hp` 0 and `width_cv` unpatched decode back to
  the inputs (bit-exact at ordinary levels; a channel more than ~10⁹ times
  smaller than the other can lose its last bits).
- **Single input:** if only one of `in_l`/`in_r` is patched, it *is* the mid,
  at full level, not halved. `side` is silent and `out_l = out_r = mid =`
  the input; `width`, `width_cv` and `side_hp` have no effect.
- **Bass mono:** with `side_hp` on, the side is highpassed before width and
  decode. Below the corner the decode collapses to the middle: one octave
  under the corner the side is down ≈12 dB, two octaves ≈24 dB. `mid` is
  untouched.
- The filter keeps its memory across blocks and is block-size exact. A
  corner change applies new coefficients on the same memory (no reset, no
  click). The memory is discarded whenever `side_hp` is 0, an input is
  unpatched, or both are. Switching the filter back on starts it from rest.
- With `side_hp` at 0 no filter runs at all; the module is the stateless
  sum/difference pair.
- `width_cv` is per sample (smooth, audio-rate capable) and clamped after the
  add, so ±inf just pins w at 2 or 0. A NaN `width_cv` sample is not
  scrubbed: it makes `out_l`/`out_r` NaN at that sample (`mid` and `side`
  unaffected).

## Node UI
`width` slider 0…2 (`%.2f x`); `side_hp` drag 0…500 (`%.0f Hz`).

## Persistence
Both parameters are saved. The side-filter memory is runtime-only.

## Reconstruction notes
- Reference: RBJ-cookbook highpass biquad (Q 0.707) on the side signal.
- Pinned by tests: width 1 decode ≈ input (1e-6); the encode is the sum /
  difference ÷ 2; a hard-panned input encodes to M = S = 0.5. Width 0 gives
  dual mono and width 2 doubles the side. `width_cv` adds per sample and
  clamps at 0 and 2. A single input is level-preserving mono on either jack;
  both unpatched gives silence. `side_hp` 0 is bit-exact and never runs the
  filter. With `side_hp` on, the low side collapses while mid is untouched,
  the slope is 12 dB/oct, the `side` jack carries the filtered side, and
  width scales the filtered side. Mono passthrough ignores `side_hp`. The
  filter is block-size exact; corners are held to 20…500; turning it off
  drops the memory.
