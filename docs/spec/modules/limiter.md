# `limiter` — Limiter
> Brickwall lookahead peak limiter: the output never exceeds `ceiling`; fixed latency equal to the lookahead.

| Property | Value |
|---|---|
| Category | Effects |
| Reference class | `Limiter` — `src/pysynthrack/modules/limiter.py` |
| Reference renderer | `_render_limiter` — `src/pysynthrack/audio/renderers/dynamics.py` |
| Polyphony | Voice-aware on `in` (layout-deciding): each row is limited independently (no cross-row ducking) with its own delay line and gain envelope |
| Channels | Mono |
| Latency | L = max(1, round(`lookahead` · fs / 1000)) samples on the whole output, ties rounding to even (5 ms → 220 at 44.1 kHz; 1 ms → 44; 10 ms → 441). Constant for a given `lookahead`, independent of block size. There is no dry path |
| External resources | None |

## What it does
The "can't clip" stage at the end of a chain: whatever arrives, the output
peak stays at or below `ceiling`. Unlike the compressor there is no ratio; it
is an absolute wall. The audio is delayed by the lookahead window while the
undelayed signal is watched, so the gain eases down in a straight line that
lands exactly on each peak, with no hard corner, and then recovers with
`release`.

## Inputs
| Port | Kind | Meaning, range & units | When unpatched |
|---|---|---|---|
| `in` | audio | Signal to limit. | Output is silence. The delay line and envelope are held, so the samples in flight come out first when re-patched. |

## Outputs
| Port | Kind | What it carries (range & units) |
|---|---|---|
| `out` | audio | `in` delayed by L samples, times the limiter gain. \|out\| ≤ 10^(`ceiling`/20) on every sample (to single-precision rounding). Same layout as `in`. |

## Parameters
| Key | Type | Default | Range / options | Unit | What it does |
|---|---|---|---|---|---|
| `ceiling` | float | `-1.0` | UI −20…0; engine unclamped | dBFS | The wall: C = 10^(ceiling/20) (0.891 at −1). A value above 0 dBFS is honoured, so the output bus can then still clip. |
| `release` | float | `80.0` | UI 20…1000; ≤ 0 = instant | ms | Recovery time constant: the gain reduction falls to 1/e in `release`. |
| `lookahead` | float | `5.0` | UI 1…10; engine accepts any value (L ≥ 1 sample) | ms | Attack window and latency. A change clears the delay line and envelope: L_new samples of silence, then the input resumes (an audible gap and jump). |

## Behaviour
On the delayed timeline, with d[n] the sample being output:
- **Target** for each sample: `t = min(1, C / max(|sample|, 1e-9))`.
- **Lookahead ramp:** `A[n] = min over j = 0…L of (t[n + j] + j/L)`. The gain
  falls in a straight line at 1/L per sample (full scale per window) and
  reaches each dip's target exactly on that sample: a dip to t starts
  (1 − t) · L samples before the peak (a −6 dB dip starts ~L/2 early), so
  deeper dips have longer ramps, never longer than L.
- **Release:** the reduction ρ = 1 − gain jumps up at once to 1 − A when that
  is deeper, otherwise decays toward it as `ρ += c · (target − ρ)`,
  `c = 1 − exp(−1 / (release · fs / 1000))`.
- **Hard wall:** `g = min(1 − ρ, C / max(|d[n]|, 1e-9))`; `out = g · d[n]`.
- **Neutral:** while no sample in the window exceeds C and the envelope has
  fully recovered, the output is the input delayed by L, bit-exact; silence
  stays silence. After limiting, the envelope recovers asymptotically.
- Parameters are read once per block. A change of row count or of L resets
  the delay line and envelope.
- An inf sample ducks the gain to 0 around itself; that one output sample is
  NaN (0 × inf), and the limiter then recovers normally. A NaN input sample
  turns the output NaN from the first sample of the block in which it enters
  `in` (L samples plus up to one block ahead of its own delayed position) and
  permanently afterwards (flagged).
- Block-size independent: latency exact at any block size, signal bit-exact
  in practice (tests allow 1e-6), including a block size of 97.

## Node UI
Standard controls only: a slider for `ceiling` (−20…0 dBFS), a drag field for
`release` (20–1000 ms) and a slider for `lookahead` (1…10 ms).

## Persistence
All three parameters are saved. Delay line and envelope are runtime-only.

## Reconstruction notes
- Reference: slope-limited min-scan lookahead (a linear attack ramp), a
  one-pole release on the linear reduction, and a per-sample hard clamp.
- The latency uses round-half-to-even: 5 ms at 44.1 kHz is exactly 220.5
  samples and gives 220 (a half-away-from-zero round would give 221).
- Invariants pinned by tests: impulse trains at 0 / −1 / −6 / −12 dBFS, a
  0 dBFS square, a +12 dB sine and hot noise never exceed C + 1e-6, also at
  block size 97; a 0.5-peak sine comes out as the input delayed by L,
  bit-exact; an impulse reappears at 2000 + L for 1 / 5 / 10 ms and at blocks
  512 / 256 / 4096 / 333; release recovery to 1/e within 0.7…1.4 × `release`,
  and 500 ms recovers more than twice as slowly as 100 ms; one voice row
  equals mono bit-exact; rows limit independently.
