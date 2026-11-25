# `sample_hold` — Sample Hold
> Sample-and-hold or track-and-hold for CV, with a seeded per-edge probability (CV-modulatable) and an optional output glide.

| Property | Value |
|---|---|
| Category | CV & Utilities |
| Reference class | `SampleHold` — `src/pysynthrack/modules/samplehold.py` |
| Reference renderer | `_render_sample_hold` — `src/pysynthrack/audio/renderers/mod_sources.py` |
| Polyphony | Voice-aware. A voice buffer on `in`, `trig` **or** `prob_cv` puts it on the voice path, and the output gets that many rows. The row count comes from `in`, else `trig`, else `prob_cv`. Mono inputs are shared by every row; a `prob_cv` with a different row count is averaged to mono. `in` and `trig` with **different** row counts fail: the render errors and the engine silences all outputs (§6.8) |
| Channels | Mono |
| Latency | None (the output changes on the edge sample) |
| External resources | None |

## What it does
The classic stepped-random tool. On each rising edge of `trig` it grabs `in` and
holds it. Feed it noise or an LFO plus a clock for random melodies, or freeze a
modulator at chosen moments. `track` mode follows the input while the gate is
high. `prob` makes it sample only sometimes, and `glide` smooths the steps.

## Inputs
| Port | Kind | Meaning, range & units | When unpatched |
|---|---|---|---|
| `in` | cv | The signal to sample, or to follow in `track` mode. Any range. | Read as 0 (samples zeros; there is no internal noise). |
| `trig` | gate | The clock: each rising edge samples (`sample` mode) or opens a following window (`track` mode). | No edges; the output holds, and any running glide keeps converging. |
| `prob_cv` | cv | Per-edge chance: `p = clamp(prob + prob_cv_depth · cv[edge sample], 0, 1)`, read at **each rising edge's own sample** (not a block mean). A non-finite p falls back to `prob`. A voice buffer gives each row its own chance at its own edges. | p = `prob` exactly. |

## Outputs
| Port | Kind | What it carries (range & units) |
|---|---|---|
| `out` | cv | The held (or followed) value, through `glide` when it is non-zero. Starts at 0. |

## Parameters
| Key | Type | Default | Range / options | Unit | What it does |
|---|---|---|---|---|---|
| `mode` | enum | `"sample"` | `"sample"`, `"track"` | — | Sample-and-hold or track-and-hold. Any other value acts as `"sample"`. |
| `prob` | float | `1.0` | UI 0…1; engine clamps 0…1 | probability | Chance that a rising edge samples (in `track` mode, that a window runs). 1 = always; 0 = never. |
| `seed` | int | `1` | UI 0…999999; engine reads negatives as 0 | — | Seeds the probability generator. Every value, 0 included, is an ordinary deterministic seed: the same decisions every run. |
| `glide` | float | `0.0` | UI 0…5; engine ≤ 0 = off, no upper limit | s | One-pole lag on the output: the time to cover 99 % of a step. 0 = a straight wire. |
| `prob_cv_depth` | float | `1.0` | UI −2…2; engine unclamped (a non-finite value reads as 1) | probability per CV unit | Scales `prob_cv`. Negative inverts; 0 makes it inert. |

## Behaviour
- **`sample` mode.** At each winning rising edge, `out` takes the value of `in`
  at that edge's sample, starting on that same sample, and holds it until the
  next winning edge. Losing edges are ignored.
- **`track` mode.** A window is the run of high `trig` samples that begins with a
  rising edge.
  - Inside a winning window, `out` follows `in` sample by sample.
  - When the window ends, `out` holds the value from its last high sample. A
    losing window is held straight through.
  - A window still open at a block start keeps its verdict. With `prob` 1 and
    `prob_cv` unpatched, a gate that was high at the end of the last block counts
    as an open winning window, so switching to `track` under a held gate follows
    at once.
- **Probability draws.**
  - p ≥ 1 always samples and p ≤ 0 never does; neither consumes a draw.
  - Any other p takes one draw from the module's private generator and wins if
    the draw is below p.
  - Draws come in time order; on the voice path there is one draw per row per
    edge, ordered by sample, then by row.
  - The draw sequence depends only on the edge history, so it is identical at
    every block size and run to run.
  - In `track` mode the draw at a window's rising edge decides the whole window.
- **Seed.** The generator is built from `seed` at the first block. It is rebuilt
  (and the sequence restarts) on a seed change and on any layout change (mono ↔
  voice, or a new row count).
- **Glide.** Per row: y[n] = a·y[n−1] + (1 − a)·x[n], with a = exp(−ln 100 /
  (`glide`·fs)). It also lags the followed signal in `track` mode.
  - Raising `glide` from 0 starts the lag at the value currently held, so there
    is no swoop from 0.
  - Setting it back to 0 removes the lag, and the output jumps to the raw held
    value.
- **Layout change** (mono ↔ voice, or a new row count): every row restarts at
  held value 0.
- Gate edges follow the engine rule (§3.2), per row on the voice path.
- Non-finite `in` values are held and lagged as they are (not scrubbed).

## Node UI
Standard controls:
- a `mode` dropdown;
- a `prob` slider labelled "prob (chance an edge samples)";
- a `seed` integer drag;
- a `glide` drag labelled "glide (lag, 0 = off)" (0…5, `%.3f s`);
- a `prob_cv_depth` drag (−2…2, `%.2f p/unit`).

## Persistence
All parameters are saved. Held values, gate memory, track verdicts, lag state and
the generator are runtime-only. A patch replays the same probability decisions
after a reload.

## Reconstruction notes
- Invariants pinned by tests:
  - defaults (`prob` 1, `glide` 0, `sample` mode) match the plain S&H exactly,
    with no draws consumed;
  - `prob_cv` at 0 matches unpatched draw for draw, and `prob` 0.5 with +0.5 at
    depth 1 equals `prob` 1;
  - mono and voice paths are bit-exact at 64 vs 512, including with a moving CV;
  - glide reaches 99 % in `glide` seconds.
- Draws come from a seeded PCG64 generator; a port guarantees "deterministic
  per seed", not the reference's exact decisions.
