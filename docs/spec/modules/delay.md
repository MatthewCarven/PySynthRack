# `delay` — Delay
> Analog-voiced feedback echo: darkening repeats, time CV, freeze hold, clock sync with feel, and ping-pong stereo.

| Property | Value |
|---|---|
| Category | Effects |
| Reference class | `Delay` — `src/pysynthrack/modules/delay.py` |
| Reference renderer | `_render_delay` — `src/pysynthrack/audio/renderers/reverb_delay.py` |
| Polyphony | Voice-aware on `in` (layout-deciding): one line per row. `time_cv`: mono or 1-row → shared; same row count → per row; any other row count → the mean of its rows, shared; with mono `in`, a voice-buffer CV is averaged. `freeze` and `clock` voice buffers are summed (any row high) and shared by every row, as is `spread` |
| Channels | Mono `out`; optional ping-pong pair `out_l` / `out_r`, computed only while either is cabled; all outputs take `in`'s layout |
| Latency | None: the dry is undelayed; the first echo arrives one delay time later |
| External resources | None |

## What it does
A feedback echo whose repeats darken on every pass, like tape or
bucket-brigade echoes. `time` sets the spacing (slapback to 2 s),
`feedback` the number of repeats, `tone` the darkening, `mix` the balance.
`time_cv` bends the time (wow, dub throws). `freeze` hangs the last echo
indefinitely (beat repeat). A clock on `clock` locks the time to `division`
ticks × `feel`. Cable `out_l` / `out_r` and the repeats ping-pong.

## Inputs
| Port | Kind | Meaning, range & units | When unpatched |
|---|---|---|---|
| `in` | audio | Signal to echo. | Outputs silent; the line is kept (reconnecting does not cut the tail) and a cabled clock is still measured. |
| `time_cv` | cv | Per sample: delay = `time` + `cv_depth` · cv ms (added on top of the locked time while clocked). Not sanitised: one NaN sample poisons the line for good (flagged). | No modulation. |
| `freeze` | gate | High hangs the echo (Behaviour); ORed with the `freeze` parameter. | Only the parameter freezes. |
| `clock` | gate | Rising edges lock the echo to `division` ticks × `feel` (Behaviour). | `time` rules; the measurement is forgotten. |

## Outputs
| Port | Kind | What it carries (range & units) |
|---|---|---|
| `out` | audio | (1 − mix) · in + mix · echo (the undamped read). Unaffected by the stereo jacks. |
| `out_l` | audio | (1 − mix) · in + mix · (h · mid + f · side), h = 1 − spread/2, f = spread/2: the ping-pong's left, first repeat on the left. |
| `out_r` | audio | (1 − mix) · in + mix · (h · mid − f · side): the right. Swap the cables to start the bounce on the right. |

## Parameters
| Key | Type | Default | Range / options | Unit | What it does |
|---|---|---|---|---|---|
| `time` | float | `300.0` | UI 1…2000; engine clamps the effective delay (after CV) to 2 samples…2000 ms + 2 samples | ms | Echo spacing; ignored while clock-locked. Changes jump (no smoothing). |
| `feedback` | float | `0.4` | UI 0…0.98; engine clamps 0…0.98 | — | Fraction of the damped echo written back; each repeat ≤ feedback × the one before. |
| `tone` | float | `0.5` | UI 0…1; engine clamps 0…1 | — | One-pole low-pass in the feedback path at 200 · 90^tone Hz (200 Hz…18 kHz; ≈ 1.9 kHz at 0.5). |
| `mix` | float | `0.35` | UI 0…1; engine clamps 0…1 | — | Dry/wet; 0 = every output equals the input exactly. |
| `cv_depth` | float | `50.0` | UI 0…2000; not clamped | ms per CV unit | Scales `time_cv`. |
| `freeze` | bool | `false` | `false`, `true` | — | Panel hold, ORed with the gate. Ticking acts as a rising edge at the first sample of the block it is seen in; clearing acts as a fall. |
| `division` | float | `1.0` | UI 0.25…64; engine clamps 0.25…64 (non-finite → 1) | clock ticks | Echo length in ticks while locked. |
| `feel` | enum | `"straight"` | `"straight"` (×1), `"dotted"` (×3/2), `"triplet"` (×2/3) | — | Multiplier on the locked time; any other value acts as straight. |
| `spread` | float | `1.0` | UI 0…1; engine clamps 0…1 (non-finite → 1) | — | Ping-pong width: the far side's level is 1 − spread; 0 makes both jacks equal `out`. Output-only, immediate. |

## Behaviour
- **Loop.** echo = the line read `delay` samples back (linear interpolation;
  whole-sample delays read exactly); the line is written in + feedback ·
  LP(echo). The outputs use the undamped echo, so the first repeat is
  undamped and each later one is damped once more. `time_cv` acts per sample.
- **Freeze.** A per-sample envelope e ramps linearly 0 → 1 over
  round(0.010 · fs) samples from a rising edge (> 0.5) and back over the same
  from a fall; an edge mid-ramp continues from the current level. Each sample
  blends: fed-back signal damped → raw read, loop gain feedback → exactly 1,
  input into the line → muted, read position → the held delay D.
  D = round(delay at the rising edge) samples, latched per row at a rise that
  finds e = 0 (a re-rise during the release keeps the old D). Fully held, the
  line repeats bit for bit (neither decays nor grows); `time` / `time_cv` do
  not move it until release. The dry never sees the gate. On release the held
  loop decays normally.
- **Clock measure.** Rising edges (> 0.5) are timed in samples; span = the
  distance across the last three edges (two ticks). The echo locks on the
  third edge (until then `time` rules, bit-exact). Locked delay
  T = max(2, round(span · division · num / (2 · den))) samples (num/den from
  `feel`), halved repeatedly while above 2000 ms so it stays on the beat.
  Span changes within max(2, ⌊span/1024⌋) samples are ignored. An interval that
  differs from the one two ticks earlier by more than that restarts the
  measurement from that edge: resets, short stops and tempo steps never
  produce a wrong span, the echo holds meanwhile, and a real tempo step
  retargets on its third tick. A clock that stops keeps the last time.
- **Retarget fades.** While clocked (or fading home after the clock is
  unpatched), every change of target — the lock, a new span, a `division` or
  `feel` move, the unpatch — crossfades old and new reads linearly over
  round(0.010 · fs) samples, starting at the measuring edge or the block
  start. One fade at a time; a new target waits (a dragged `division` moves in
  10 ms steps); a retarget waits out a freeze hold and its release. A locked
  read with no `time_cv` is whole samples.
- **Ping-pong.** A second "side" line takes the same reads with the feedback
  negated (written in − feedback · LP(side read)); mid ± side form a hard
  cross-coupled pair: an impulse lands L, R, L, R with the far side exactly
  silent. Freeze holds the side with gain −1, so a hold keeps bouncing.
  Uncabling both jacks discards the side line; re-cabling starts it empty
  (old echoes then play centred at half level per side; new notes bounce).
- A change of `in` layout or sample rate clears the line (the clock
  measurement is kept).
- Bit-exact at any block size, freeze and clock edges, fades and stereo
  included. Exact neutrals: `mix` 0 → input on every output; `feedback` 0,
  `mix` 1, `tone` 1 → a single echo exactly `time` late; a cabled gate that
  never rises ≡ unpatched.

## Node UI
Standard controls: drags for `time` (1–2000 ms), `cv_depth`
(0–2000 ms/unit) and `division` (0.25–64 "ticks"); sliders for `feedback`
(0–0.98), `tone`, `mix` and `spread` (labelled "spread (out_l/r)"); a combo
for `feel`; a checkbox labelled "freeze (or gate)".

## Persistence
All parameters are saved. Lines, damping memory, the freeze ramp and latch,
and the clock measurement are runtime-only.

## Reconstruction notes
- Reference: linear-interpolated delay line with a one-pole damper in the
  loop; the ping-pong side line is the same loop with the feedback negated.
- Invariants pinned by tests: `mix` 0 exact; one tap exactly `time` late;
  repeats ≤ feedback × previous; runaway feedback bounded; one row ≡ mono;
  freeze lossless over 10 s with spacing round(time) that `time_cv` cannot
  move; block-size independence; T for each `division` / `feel`; the break
  rule; ping-pong far side exactly 0; `out` unchanged by the stereo jacks.
