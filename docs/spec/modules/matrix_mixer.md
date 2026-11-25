# `matrix_mixer` — Matrix Mixer
> 4×4 bipolar gain matrix with a per-column CV and an optional soft ceiling: the guarded door for feedback patching.

| Property | Value |
|---|---|
| Category | Routing & VCA |
| Reference class | `MatrixMixer` — `src/pysynthrack/modules/matrix_mixer.py` |
| Reference renderer | `_render_matrix_mixer` — `src/pysynthrack/audio/renderers/cv_routing.py` |
| Polyphony | Voice-aware and stateless. Each column's output takes the layout of the rows that feed it: mono rows are shared by every voice row, and a one-row voice buffer counts as mono. The column's `cv_c` combines the same way. Voice buffers with **different row counts** meeting in one column (via non-zero gains, or with that column's CV) make the render fail: engine-wide silence, as for `vca` |
| Channels | Four independent mono channels |
| Latency | None (a loop-closing cable adds one block; see Behaviour) |
| External resources | None |

## What it does
Four inputs (rows) routed to four outputs (columns) through sixteen gains
from −1 to +1. A negative gain flips the phase. The default is the identity
diagonal, a clean four-channel pass. Its real job is feedback: patch an
output through a delay or a reverb and back into an input to get
regenerating echoes, shimmer or drones. The soft ceiling keeps a hot loop
bounded.

## Inputs
| Port | Kind | Meaning, range & units | When unpatched |
|---|---|---|---|
| `in_1` | audio | Row 1 source. | Row 1 adds nothing to any column. |
| `in_2` | audio | Row 2 source. | Row 2 adds nothing. |
| `in_3` | audio | Row 3 source. | Row 3 adds nothing. |
| `in_4` | audio | Row 4 source. | Row 4 adds nothing. |
| `cv_1` | cv | Column 1 level, linear, per sample, no depth knob: it multiplies `out_1` before the ceiling. | Counts as 1. |
| `cv_2` | cv | Column 2 level, the same way. | Counts as 1. |
| `cv_3` | cv | Column 3 level, the same way. | Counts as 1. |
| `cv_4` | cv | Column 4 level, the same way. | Counts as 1. |

## Outputs
| Port | Kind | What it carries (range & units) |
|---|---|---|
| `out_1` | audio | `ceil(cv_1 · Σ_r g_r1 · in_r)`; `ceil` is the soft ceiling when `soft_clip` is on, otherwise the identity. |
| `out_2` | audio | The same for column 2. |
| `out_3` | audio | The same for column 3. |
| `out_4` | audio | The same for column 4. |

## Parameters
| Key | Type | Default | Range / options | Unit | What it does |
|---|---|---|---|---|---|
| `g11` | float | `1.0` | −1…1 (UI drag and engine clamp) | linear | Gain from `in_1` to `out_1`. |
| `g12` | float | `0.0` | −1…1 | linear | `in_1` → `out_2`. |
| `g13` | float | `0.0` | −1…1 | linear | `in_1` → `out_3`. |
| `g14` | float | `0.0` | −1…1 | linear | `in_1` → `out_4`. |
| `g21` | float | `0.0` | −1…1 | linear | `in_2` → `out_1`. |
| `g22` | float | `1.0` | −1…1 | linear | `in_2` → `out_2`. |
| `g23` | float | `0.0` | −1…1 | linear | `in_2` → `out_3`. |
| `g24` | float | `0.0` | −1…1 | linear | `in_2` → `out_4`. |
| `g31` | float | `0.0` | −1…1 | linear | `in_3` → `out_1`. |
| `g32` | float | `0.0` | −1…1 | linear | `in_3` → `out_2`. |
| `g33` | float | `1.0` | −1…1 | linear | `in_3` → `out_3`. |
| `g34` | float | `0.0` | −1…1 | linear | `in_3` → `out_4`. |
| `g41` | float | `0.0` | −1…1 | linear | `in_4` → `out_1`. |
| `g42` | float | `0.0` | −1…1 | linear | `in_4` → `out_2`. |
| `g43` | float | `0.0` | −1…1 | linear | `in_4` → `out_3`. |
| `g44` | float | `1.0` | −1…1 | linear | `in_4` → `out_4`. |
| `soft_clip` | bool | `true` | `true` / `false` | — | Turns the output ceiling on or off. |

## Behaviour
- Key pattern: `g{r}{c}` is the gain from input row r to output column c.
  The engine clamps each gain to ±1; a non-numeric value counts as 0 (a NaN,
  which only a hand-edited file can hold, reads as −1).
- **Soft ceiling** (`soft_clip` on), applied per sample to each column:
  `y = x` where |x| ≤ 0.95; above that,
  `y = sign(x) · (0.95 + 0.05 · tanh((|x| − 0.95) / 0.05))`. Below the knee
  it is bit-exact, at the knee it is continuous with unit slope, it is
  monotonic, and it never passes ±1.0 (±inf maps to ±1). NaN passes through.
  Off: the column is unbounded.
- **Neutral:** the default identity with `soft_clip` on passes each input to
  its own output bit for bit, provided |x| ≤ 0.95.
- An output with no contributing row (every feeding input unpatched, or
  every gain into it 0) is exact mono silence. Its `cv` is then ignored.
- **Feedback:** the module adds no latency itself, but when a cable into a
  `matrix_mixer` would close a cycle, it is the one made late-read (engine
  chapter §4.3, pass 1). The matrix then hears that source's previous block,
  so the loop has exactly one block of latency, and a fresh loop's first
  block reads silence. Feed-forward paths through the matrix stay
  zero-latency.
- A single gain cannot exceed 1, so a loop gain above 1 needs parallel return
  paths (one return into two rows). With `soft_clip` on, such a runaway loop
  settles at the ceiling; with it off it grows without bound until the bus
  clips.

## Node UI
- The sixteen gains form a **4×4 grid** of compact drag fields (−1…1, step
  0.01, `%.2f`). Rows are labelled `in1`…`in4` and columns `out1`…`out4`.
  The grid replaces sixteen separate parameter rows. In the reference, the
  grid cells do not respond to the mouse-wheel nudge that other parameter
  widgets have (flagged).
- `soft_clip` is a checkbox below the grid.

## Persistence
All seventeen parameters are saved. The module itself has no runtime state;
a loop's previous-block buffer is engine state (§4.3).

## Reconstruction notes
- Pinned by tests: identity default with `soft_clip` on is bit-exact, and an
  unfed column is exact zeros. A gain is exact, and −1 is an exact phase
  flip. Gains clamp to ±1; rows sum; a column CV scales only its own column.
  The ceiling is bit-exact below 0.95, never exceeds 1, and is monotonic.
  Cycle-closing cables into the matrix are marked late while the forward
  order is kept; an acyclic patch has no late cables. A loop with `soft_clip` stays
  finite, and the same loop without it grows. Loop latency is exactly one
  block, and a fresh loop's first block is silent. The forward path is
  block-size exact (64 vs 1024). Voice-buffer rows pass per row.
