# `clock` — Clock
> Tempo-driven gate pulse train with swing, a run/hold and reset transport, and CV-modulated tempo.

| Property | Value |
|---|---|
| Category | Modulation |
| Reference class | `Clock` — `src/pysynthrack/modules/clock.py` |
| Reference renderer | `_render_clock` — `src/pysynthrack/audio/renderers/sequencing.py` |
| Polyphony | Mono. Voice-slot sources are collapsed: `reset` / `run` are summed across slots (any voice high reads high); `bpm_cv` / `swing_cv` are averaged over all voice slots (idle ones included) and the block |
| Channels | Mono |
| Latency | None — every edge lands on its exact sample, including the `reset` / `run`-rise sample itself |
| External resources | None |

## What it does
The rack's metronome. Turns a tempo into a steady 0/1 gate pulse train on
`out` for other modules to step off (sequencer `clock`, envelope triggers,
sample-and-hold, dividers). It has its own transport — `run` (play/hold) and
`reset` (the downbeat) — and a `swing` that delays every second pulse.

## Inputs
| Port | Kind | Meaning, range & units | When unpatched |
|---|---|---|---|
| `reset` | gate | A rising edge restarts the clock **at that sample**: phase 0, the gate is high on the reset sample itself, the following pulses count from it, and the pulse there is an even (straight) one. A reset while the gate is already high just extends that pulse (no new rising edge). | Free-running. |
| `run` | gate | High = running. Low = held: output low, phase and even/odd count frozen. A rising edge is a restart exactly like `reset` — the first pulse lands on the sample play starts. | Always running. |
| `bpm_cv` | cv | Tempo: `bpm_eff = bpm · 2^clamp(bpm_cv_depth · mean(cv), −6, +6)` — tempo doublings per CV unit, read once per block (block mean). A non-finite mean reads as 0. | Tempo is exactly `bpm`. |
| `swing_cv` | cv | Swing: `swing_eff = clamp(swing + swing_cv_depth · mean(cv), 0, 0.75)`, block mean, non-finite mean read as 0. Latched (see Behaviour). | Swing is the knob alone. |

## Outputs
| Port | Kind | What it carries (range & units) |
|---|---|---|
| `out` | gate | 0/1 pulse train at `bpm_eff / 60 · division` Hz, high for the first `pulse_width` of each period (odd periods shifted late by the swing). |

## Parameters
| Key | Type | Default | Range / options | Unit | What it does |
|---|---|---|---|---|---|
| `bpm` | float | `120.0` | UI 20…300; engine accepts any positive value (floored at 1e-6) | BPM | Tempo. |
| `division` | float | `4.0` | UI 0.25…16; engine any positive value (floored at 1e-6) | pulses per beat | 1 = quarters, 2 = eighths, 4 = sixteenths. Pulse rate = `bpm / 60 · division` (default 8 Hz). |
| `pulse_width` | float | `0.5` | UI 0.01…0.99; engine clamps 0.001…0.999 | fraction of the period | Duty cycle. |
| `bpm_cv_depth` | float | `1.0` | UI 0…4; engine unclamped | tempo doublings per CV unit | Scales `bpm_cv` (+1 doubles the tempo at depth 1). 0 disables the input. |
| `swing` | float | `0.0` | UI 0…0.5; engine clamps 0…0.75; non-numeric or NaN reads as 0 | fraction of the period | Every second pulse starts this fraction of the current period late (0.33 ≈ triplet feel, 0.5 = hard shuffle). 0 = straight. |
| `swing_cv_depth` | float | `0.5` | UI 0…1; engine unclamped (non-finite reads as 0) | swing units per CV unit | Scales `swing_cv`. 0 disables the input. |

## Behaviour
- **Edge placement.** Period `P = 60 · fs / (bpm_eff · division)` samples.
  Counting samples from the last restart (module start, a `reset` edge or a
  `run` rise; the restart sample is k = 0), the straight gate is high on
  sample k iff `frac(k / P) < pulse_width`. So a fresh or restarted clock
  rises on its very first sample, and every later rising edge is the first
  sample at or after each boundary `m · P` — exactly on it when P is a whole
  number of samples. At 44.1 kHz and the defaults (P = 5512.5): rises at 0,
  5513, 11025, 16538…, first fall at 2757.
- **Exact and drift-free:** the edge pattern is identical at every block
  size and does not drift over time.
- **Tempo changes** (knob or the `bpm_cv` block mean) apply from the next
  block and are phase-continuous: the phase and the even/odd count reached
  are kept and the new rate continues from them. No tempo change happens
  inside a block.
- **Swing.** Periods alternate even/odd, counted from the last restart (the
  restart's period is even). Even periods are sample-for-sample the straight
  clock. On odd periods the gate is high iff
  `swing_eff ≤ frac(k / P) < swing_eff + pulse_width`, but always low on the
  last sample of the period — so the late pulse keeps its width yet ends at
  least one sample before the next even pulse (past
  `swing + pulse_width = 1` the odd pulse is shorter, and every downbeat
  still rises). Swing is a fraction of the current period, so it scales with
  `bpm_cv`.
- **Swing latch.** The effective swing (knob + CV) takes effect only at an
  even period start (or a restart) and holds through the following odd
  period; a change mid-pair waits. Result: exactly one rising edge per
  period whatever the swing does.
- **Hold.** While `run` is low nothing advances and the output is 0. A
  `reset` edge during a hold zeros the phase but emits nothing; the `run`
  rise restarts anyway.
- **Edge detection** follows engine §3.2 (an edge straddling a block
  boundary counts once). Several restarts in one block are each honoured at
  their own sample.
- **Transport Stop/Start** does not restart the clock: it resumes from the
  phase it stopped at. Only a `reset` / `run` edge restarts it.
- **Neutral settings (exact):** `swing` 0 with `swing_cv` unpatched is the
  straight clock; a `run` cable high throughout plus a `reset` cable that
  never rises equals both unpatched; either CV at depth 0 equals that jack
  unpatched.

## Node UI
Standard parameter controls only: `bpm` slider (`BPM`), `division` drag
(`/beat`), `pulse_width` slider, `bpm_cv_depth` drag (`dbl/unit`), `swing`
slider labelled `swing (0.33 = triplet)` stopping at 0.5, `swing_cv_depth`
drag (`swing/unit`).

## Persistence
All six parameters are saved. Phase, even/odd count, latched swing and edge
memory are runtime-only.

## Reconstruction notes
- The reference counts samples as an exact integer from an anchor re-set at
  each tempo change (phase = an exact numerator over `60 · fs`), so an
  integer `bpm · division` gives exact edges.
- Pinned by tests (44.1 kHz): rises `[0, 5513, 11025, 16538]`; a reset at
  3000 is high at 3000 followed by the fresh clock's edges; a reset inside a
  pulse extends it (falls at reset + 2757); `bpm_cv` +1 → 16 Hz; an absurd
  CV caps at ×64; swing 0.33 puts odd edges exactly 1819 samples late
  (`[0, 7332, 11025, 18357, …]`) with even edges and widths untouched;
  swing 0.5 + width 0.5 gives odd widths 2755 vs 2757; a hand-edited swing
  0.9 acts as 0.75; a 0.5 Hz LFO on `swing_cv` over 10 s yields exactly the
  straight clock's 80 edges; identical output at block sizes 64/128/512/1000.
