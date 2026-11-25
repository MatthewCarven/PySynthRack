# `burst` — Burst
> Ratchet generator: each trigger fires `count` gates, free-running with an accelerando/ritardando warp or on clock edges, plus a decaying per-gate CV.

| Property | Value |
|---|---|
| Category | Modulation |
| Reference class | `Burst` — `src/pysynthrack/modules/clockwork.py` |
| Reference renderer | `_render_burst` — `src/pysynthrack/audio/renderers/clockwork.py` |
| Polyphony | Mono. Voice-slot inputs are summed: `trigger` / `clock` read high while any slot is high; `count_cv` is the sum of the slots at the trigger sample |
| Channels | Mono |
| Latency | None — a free-running burst's first gate rises on the trigger sample; clocked gates rise on their clock edge's sample |
| External resources | None |

## What it does
One trigger in, a burst of gates out: drum rolls, ratchets and flams.
Free-running, the `count` gates are spaced at `rate`, with `spread` bending the
grid into an accelerando or a ritardando; with `clock` patched they land on
every `division`-th clock edge instead. `env` steps down by `(1 − decay)` per
gate, so it can go straight into a VCA for decaying ratchets with no envelope.
A sequencer into `count_cv` writes the ratchet count per step.

## Inputs
| Port | Kind | Meaning, range & units | When unpatched |
|---|---|---|---|
| `trigger` | gate | Each rising edge starts a burst, cancelling whatever is left of the previous one. A trigger held high is one edge. | Never fires; both outputs stay 0. |
| `clock` | gate | Patching it (a cable present, even a silent one) selects clocked mode: the burst's gates land on clock edges and `rate` / `spread` are ignored. | Free-running mode. |
| `count_cv` | cv | Sets that burst's count, read at the **trigger edge's own sample** and latched: `count_eff = clamp(count + round(count_cv_depth · cv), 1, 16)`. Later CV moves do not change a running burst. A non-finite value at a trigger raises an error in the reference (engine-wide failure, §6.8; flagged): a port should read it as 0. | Count is the knob. |

## Outputs
| Port | Kind | What it carries (range & units) |
|---|---|---|
| `gate` | gate | 0/1: the burst's gates. |
| `env` | cv | `(1 − decay)^k` while gate k is high (k = 0 for the first gate, so it starts at 1.0); 0 between and after gates. |

## Parameters
| Key | Type | Default | Range / options | Unit | What it does |
|---|---|---|---|---|---|
| `count` | int | `3` | UI 1…16; engine truncates to an integer, clamps 1…16 | gates | Gates per burst (before `count_cv`). |
| `rate` | float | `8.0` | UI 0.5…50; engine clamps 0.5…50 (non-numeric → 8) | Hz | Free-running gate rate: the burst spans `count_eff / rate` s, one gate every 1/`rate` s when unwarped. Ignored in clocked mode. |
| `division` | int | `1` | UI 1…8; engine truncates, clamps 1…8 | clock edges per gate | Clocked mode: a gate on every `division`-th clock edge. |
| `decay` | float | `0.3` | UI 0…1; engine clamps 0…1 | fraction per gate | `env` taper. 0 = flat 1.0; 1 = 1.0 on the first gate and 0 on the rest (the gates still fire). |
| `spread` | float | `0.0` | UI −1…1; engine clamps −1…1 | — | Grid warp, free-running only: negative = accelerando (gaps shrink), positive = ritardando (gaps widen), 0 = even. |
| `count_cv_depth` | float | `8.0` | UI 0…16; engine unclamped (non-numeric → 8) | gates per CV unit | Scales `count_cv`. 0 makes the jack inert; negative inverts. |

A non-numeric `count`, `division`, `decay` or `spread` (hand-edited patch)
raises an error every block in the reference (flagged).

## Behaviour
- **Free-running schedule.** The whole burst is fixed at the trigger sample t0
  from that block's parameters. With D = `count_eff / rate` s, e = 2^`spread`
  and T_k = D · (k / count_eff)^e (so T_count = D), gate k (k = 0…count_eff−1)
  starts at sample `t0 + round(fs · T_k)` and lasts
  `max(1, round(0.4 · fs · (T_(k+1) − T_k)))` samples: 40 % of its own gap.
  Gate 0 rises on the trigger sample; the burst ends within D. Later edits to
  `rate`, `spread` or `decay` do not touch a burst already scheduled.
- Examples at 44.1 kHz: defaults give gates at t0, t0 + 5512, t0 + 11025, each
  2205 samples, `env` 1.0, 0.7, 0.49. `count` 4 at 8 Hz starts at 0, 11025,
  15592, 19096 (`spread` −1) or 0, 1378, 5512, 12403 (`spread` +1).
- **Clocked mode.** The first gate is on the first clock rising edge at or after
  the trigger (the same sample counts); then one on every `division`-th clock
  edge, counted from that first edge, until `count_eff` gates have fired. Each
  gate mirrors the clock: high from its edge while the clock stays high. `env`
  is (1 − `decay`)^k with the `decay` current at that gate's edge. A patched
  clock that never ticks fires nothing.
- **Retrigger.** A trigger edge mid-burst drops every pending gate, re-reads
  `count_cv` and starts over at k = 0. Free-running, the new first gate rises
  on the retrigger sample: a gate that was high just continues, with no falling
  edge, and `env` jumps to 1.0 (flagged). Clocked, a gate already mirroring the
  clock finishes, and the new burst's first gate is on the first clock edge at
  or after the retrigger (the same sample counts).
- **Edge detection:** house rule (§3.2); on a shared sample the trigger is
  processed before the clock.
- Exact and block-size independent. Transport Stop/Start resumes a burst in
  flight.
- **Neutral settings (exact):** `count_cv` at depth 0 equals unpatched (for
  finite CV values: a non-finite one still raises, since 0 × NaN is NaN).

## Node UI
Standard parameter controls only: `count` slider (1…16), `rate` drag
(`%.1f Hz`), `division` slider (1…8), `decay` and `spread` sliders (`%.2f`),
`count_cv_depth` slider labelled `count_cv_depth (gates/unit)` (0…16).

## Persistence
All six parameters are saved. Scheduled gates, the clocked-mode countdown, edge
memory and the sample counter are runtime-only.

## Reconstruction notes
- Roundings are round-half-to-even (0.125 s × 44100 = 5512.5 → 5512).
- Pinned by tests (fs 1000): `count` 5 at 50 Hz fires exactly 5 gates;
  `spread` 0, `count` 4 at 20 Hz spaces them 50 ± 1 samples; `spread` +1 widens
  and −1 shrinks the gaps; `decay` 0.5 gives `env` 1, 0.5, 0.25; a retrigger at
  150 ms (`count` 8, 10 Hz) gives 8–10 gates in all, the restarted burst
  reaching its tail; clocked `division` 2 on a 20-sample clock fires on
  multiples of 40; `count_cv` 3 + 8 × 0.5 gives 7 gates, latched at the trigger
  even if the CV then drops; ±9 CV clamps to 16 / 1; an empty `count_cv` cable
  equals no jack.
