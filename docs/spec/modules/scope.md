# `scope` — Scope
> Inline oscilloscope: bit-exact pass-through plus a triggered single, dual or XY waveform display with optional afterglow.

| Property | Value |
|---|---|
| Category | CV & Utilities |
| Reference class | `Scope` — `src/pysynthrack/modules/scope.py` |
| Reference renderer | `_render_scope` — `src/pysynthrack/audio/renderers/io.py` |
| Polyphony | Shape-transparent pass-through; the display shows voice slots summed |
| Channels | Two independent pass-throughs (`in` → `out`, `in_r` → `out_r`) |
| Latency | None |
| External resources | None |

## What it does
A debugging and demo tap: audio (or CV) goes through untouched while the node
draws it. The window is 10 divisions of `time_div` ms; each pixel column shows
the min and max of its slice, so a one-sample click can never hide. A `cv`
jack draws control signals without a bridge, `trig` locks the sweep to a
clock, and `xy` mode is a goniometer.

## Inputs
| Port | Kind | Meaning, range & units | When unpatched |
|---|---|---|---|
| `in` | audio | Main trace (voice slots summed for display) and pass-through source for `out`. | `out` is silent; the main trace comes from `cv`. |
| `in_r` | audio | Second trace (dual / xy) and pass-through source for `out_r`. | `out_r` is silent; no second trace (xy y = 0). |
| `cv` | cv | Fallback main trace, used only while `in` is unpatched; no pass-through. | Ignored. |
| `trig` | gate | External trigger (voice slots summed): the sweep starts at its last upward crossing of 0.5 that leaves a full window. Overrides `trigger` / `level`. | The level trigger (`trigger`, `level`) aligns the sweep. |

## Outputs
| Port | Kind | What it carries (range & units) |
|---|---|---|
| `out` | audio | `in`, bit-exact, same voice layout (silence if unpatched). |
| `out_r` | audio | `in_r`, bit-exact, same voice layout (silence if unpatched). |

## Parameters
| Key | Type | Default | Range / options | Unit | What it does |
|---|---|---|---|---|---|
| `time_div` | float | `10.0` | UI 1…500 | ms/div | Window = 10 divisions = `round(time_div·10·sr/1000)` samples (min 2), limited to the captured history (6 s). |
| `gain` | float | `1.0` | UI 0.1…10; ≤ 0 treated as 1 | × | Vertical scale (both axes in xy): ±1/`gain` fills the face; the trace is clipped at the edges. |
| `trigger` | enum | `"rising"` | `"free"`, `"rising"`, `"falling"` | — | Sweep alignment on the main trace. Any other value behaves as `"free"`. |
| `level` | float | `0.0` | UI −1…1 | signal units | Trigger threshold (before `gain`). |
| `freeze` | bool | `false` | — | — | Stops repainting: the picture (afterglow included) holds while audio and capture continue; un-freezing jumps to the live view. |
| `mode` | enum | `"mono"` | `"mono"`, `"dual"`, `"xy"` | — | Main trace only; both traces overlaid on the same axes; or `in` (x) against `in_r` (y). Any other value behaves as `"mono"`. |
| `afterglow` | bool | `false` | — | — | Phosphor persistence: keep the last `glow_frames` repaints on the face, fading. |
| `glow_frames` | int | `8` | 2…16 (clamped; junk → 8) | repaints | Repaints kept by the afterglow, the live one included. |

## Behaviour
- The display is GUI-side, repainted once per GUI frame from the newest
  capture; the audio path never reads the display parameters, so the outputs are
  identical whatever they are.
- Alignment: `rising` starts the window at the last sample where the trace goes
  from below `level` to at/above it (`falling`: from above to at/below) that
  still leaves a full window after it — the trigger point sits at the left edge.
  No crossing (or `free`) → the newest window (right edge = now). With `trig`
  patched: its last rising edge; none → the newest window. The search spans one
  window plus max(one window, 1 s) of history.
- `mono` and `dual`: 200 columns across the window, each drawn as a vertical
  stroke from its slice's min to max; fewer samples than columns gives a
  staircase. A non-finite slice repeats the column to its left.
- `xy`: about 200 points spaced evenly across the window, joined as a line
  (mono signal = diagonal; stereo width opens it into a cloud). With `in_r`
  unpatched y is 0.
- With only `in_r` patched (no `in`, no `cv`) the window and trigger run on
  `in_r`: `dual` draws it alone; `mono` and `xy` draw nothing.
- Afterglow: a repaint `age` repaints old is drawn at alpha
  `255 · (1/glow_frames)^(age/(glow_frames − 1))` (74 % per step at 8, 83 % at
  16; the oldest at 1/`glow_frames`). Changing `mode` or `glow_frames` restarts
  the glow; unticking restores the single live trace.
- Unpatching a jack does not clear its capture: the reference keeps drawing a
  stale, looping (up to 6 s old) second or main trace, and a stale `trig` keeps
  aligning the sweep, until the node is re-created.

## Node UI
A 220×110 px face: dark background, a centre cross-hair (no division
graticule), main trace green, second trace amber. Controls: `time_div` drag
(`ms/div`), `gain` drag (`x`), `trigger` dropdown, `level` slider, `freeze` and
`afterglow` checkboxes, `mode` dropdown, `glow_frames` drag (`frames`).

## Persistence
All parameters are saved. Capture history and afterglow frames are
runtime-only.

## Reconstruction notes
- Reference: the render path only records the last 6 s of each trace, time-aligned;
  trigger search and min/max decimation happen at display time.
- Invariants pinned by tests: pass-through bit-exact (mono and voice layout);
  unpatched inputs → silence; `cv` is the fallback trace; a voice input
  captures the sum; capture is block-size independent; min/max never misses a
  one-sample spike and always yields exactly 200 columns; `rising` finds the
  last crossing that fits; consecutive snapshots of a periodic signal stay
  phase-locked; `trig` overrides the level trigger; afterglow never changes the
  pass-through; the glow alpha is the phosphor decay above; glow slots rotate
  one per repaint.
