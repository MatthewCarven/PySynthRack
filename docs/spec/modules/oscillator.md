# `oscillator` — Oscillator
> Periodic tone generator: sine, saw, square/pulse, triangle in naive, PolyBLEP and wavetable flavours, with 1 V/oct FM, AM and PWM.

| Property | Value |
|---|---|
| Category | Sources |
| Reference class | `Oscillator` — `src/pysynthrack/modules/oscillator.py` |
| Reference renderer | `_render_oscillator` — `src/pysynthrack/audio/renderers/oscillators.py` |
| Polyphony | Voice-aware via `freq_cv`: a voice buffer there gives one independent phase per row. With `freq_cv` mono/unpatched there is one phase, and a voice-buffer `amp_cv` or `pw_cv` fans that one waveform out to a voice buffer (per-row level / width). Mono inputs and 1-row voice buffers are shared by every row; two voice buffers with **different row counts** (neither of them 1) on its inputs make the render fail (engine-wide silence, engine chapter §6.8) |
| Channels | Mono |
| Latency | None |
| External resources | None |

## What it does
The workhorse tone source. Pick a shape and a pitch (in Hz, or as a note plus
cents); patch a pitch CV for vibrato or audio-rate FM, a CV into `amp_cv` for
tremolo/AM, and an LFO into `pw_cv` on a pulse shape for the classic PWM pad.

## Inputs
| Port | Kind | Meaning, range & units | When unpatched |
|---|---|---|---|
| `freq_cv` | cv | Calibrated pitch, **per sample**, no depth knob: `f[n] = base · 2^cv[n]` (1 CV unit = 1 octave; audio-rate signals give true FM). `base` is `freq` (hz mode) or the note frequency (note mode). Not clamped. A voice buffer here makes the module voice-aware. | Pitch is exactly `base`. |
| `amp_cv` | cv | Linear multiplier, per sample: `out = amp · shape · cv[n]` (bipolar CV inverts). No depth knob. | Level is `amp`. |
| `pw_cv` | cv | Pulse width, per sample: `pw[n] = clamp(pulse_width + pw_cv_depth · cv[n], 0.05, 0.95)`. Voice buffer → per-row width; mono → shared by all rows. Only `square` and `square_blep` listen. | Width is `pulse_width` (clamped). |

## Outputs
| Port | Kind | What it carries (range & units) |
|---|---|---|
| `out` | audio | `amp ·` waveform (`· amp_cv`). Nominally ±`amp`; a non-50 % pulse swings asymmetrically up to ±1.9·`amp` (see Behaviour). Mono, or a voice buffer per the Polyphony row. |

## Parameters
| Key | Type | Default | Range / options | Unit | What it does |
|---|---|---|---|---|---|
| `waveform` | enum | `"sine"` | `"sine"`, `"saw"`, `"square"`, `"triangle"`, `"saw_blep"`, `"square_blep"`, `"triangle_blep"`, `"saw_wt"`, `"square_wt"`, `"triangle_wt"` | — | Shape + band-limiting method (table below). Other values: the part before the last `_` names the shape — `sine`, `saw`, `square` or `triangle` with an unknown suffix plays the naive form (`sine_blep` / `sine_wt` play the plain sine); any other shape name outputs silence. |
| `freq` | float | `440.0` | UI 20…20000; engine unclamped (negative runs the phase backwards) | Hz | Base pitch in hz mode. Ignored in note mode (the UI then keeps it showing the note's Hz, greyed). |
| `tune` | enum | `"hz"` | `"hz"`, `"note"` | — | What sets the base pitch: `freq`, or `note` + `cents`. |
| `note` | enum | `"A4"` | UI picker `"C0"`…`"B8"` (sharps); engine accepts any letter A–G, optional `#`/`b`, any integer octave | — | Note mode's note, equal temperament, A4 = 440 Hz. A name that does not parse falls back to `freq`. |
| `cents` | float | `0.0` | UI ±100 in 0.1 steps; engine clamps ±100, non-finite → 0 | cents | Note mode's continuous offset from `note` (A = 442 Hz ≈ `+7.9`). Base = `440 · 2^((midi − 69)/12 + cents/1200)`. |
| `amp` | float | `0.5` | UI 0…1; engine unclamped | linear | Output level. |
| `pulse_width` | float | `0.5` | UI 0.05…0.95; engine clamps 0.05…0.95 | duty cycle | Pulse shapes are high while the phase is below the width. 0.5 = symmetric square. |
| `pw_cv_depth` | float | `0.5` | UI 0…1 | width per CV unit | Scales `pw_cv`; 0.5 lets a ±1 LFO sweep the whole band. |

| Waveform | Shape over one cycle (phase 0→1) | Band-limiting |
|---|---|---|
| sine | sin(2π·phase) | inherently clean |
| saw / saw_blep | rising ramp −1 → +1, drop at phase 0 | naive (aliases) / PolyBLEP edge |
| square / square_blep | +1 below `pw`, −1 above, minus the DC term | naive / PolyBLEP on both edges, also while `pw` moves |
| triangle / triangle_blep | −1 at phase 0, +1 at 0.5 | naive / PolyBLAMP corners |
| saw_wt | **falling** ramp (+1 → −1): polarity inverted vs `saw` | octave-band wavetable |
| square_wt | fixed 50 % square; ignores `pulse_width`/`pw_cv` | octave-band wavetable |
| triangle_wt | **sine phase**: 0 at phase 0, +1 at 0.25 | octave-band wavetable |

## Behaviour
- **Phase:** free-running; never reset by notes or gates, kept across Stop/Start.
  A fresh mono oscillator with `freq_cv` unpatched starts at phase 0 (sine 0,
  saw −1, square +1, triangle −1); with `freq_cv` patched the first sample is
  already one increment in. Patching/unpatching a mono `freq_cv` continues the
  phase without a skipped or repeated sample.
- **Voice path:** each row integrates its own phase; idle rows keep running at
  `base · 2^(their held cv)`. A change of row count, or mono ↔ voice, restarts
  every phase at 0.
- **Pulse DC removal:** a width-`w` pulse has its DC (`2w − 1`) removed per
  sample, so its levels are `2 − 2w` and `−2w` (×`amp`); at 0.5 the correction is
  exactly zero. Narrow/wide pulses therefore peak near ±1.9·`amp`.
- `square_blep` keeps both edges band-limited under per-sample PWM; a width
  jump of more than half a cycle in one sample is only softened.
- `_wt` shapes pick their band-limited table **per sample and per voice** from
  the instantaneous frequency, so a low voice in a chord keeps its harmonics and
  a mid-block note change switches table at the change. They are peak-
  normalised (Gibbs overshoot included), so their plateau sits a little below
  ±1 (square ≈ 0.85, saw slope peaks ≈ 0.95).
- Every waveform renders identically at any block size, mono and per voice.
- **Non-finite `freq_cv`:** not defined — one NaN/inf sample poisons that
  phase permanently (flagged); the output bus then scrubs it to silence.
- Parameter edits apply at the next block; a `freq` change continues from the
  current phase (no click from a phase reset).
- On the pitch bus (0 V = C4) the oscillator is in tune only with base =
  261.6256 Hz; the default 440 Hz plays a major sixth sharp.

## Node UI
- `waveform` and `tune` dropdowns; `note` dropdown C0…B8; `cents` drag
  (`%+.1f c`); sliders/drags for the rest.
- **Tune switching keeps the pitch:** into note mode, `note` = nearest note in
  C0…B8 and `cents` = the exact remainder (clamped ±100, with a status-bar
  message when `freq` lies outside C0…B8); back to hz, `freq` = the note's Hz.
  In note mode every `note`/`cents` edit also writes the resulting Hz into
  `freq`. Whichever of `freq` / `note`+`cents` is not in charge is greyed.
- **Output-frequency readout** (read-only, refreshed ≈10×/s): `base · 2^freq_cv`
  at the last sample of the latest block, e.g. `out: 541.9 Hz  C#5 -39c`
  (2 decimals < 100 Hz, 1 decimal < 10 kHz, whole Hz above; nearest note and
  rounded cents only within 16 Hz…20 kHz). Rows that differ:
  `out: 130.8-523.3 Hz (N voices)`, N = the row count. Non-finite: `out: nan Hz`. Grey
  `out: --` while stopped or before the first block.

## Persistence
All parameters are saved (in note mode `freq` holds the mirrored note Hz).
Phases and the readout value are runtime-only.

## Reconstruction notes
- Naive shapes alias; `_blep` = PolyBLEP (saw/square) / PolyBLAMP (triangle)
  corrections; `_wt` = 11 octave-band additive tables from 20 Hz (each band
  keeps the harmonics below Nyquist at its top edge), linearly interpolated.
- Pinned invariants: block-size exactness on all ten shapes (held note,
  stepped sequence, vibrato, PWM; 64/128/512/1000); a single voice row equals
  the mono render; at `pulse_width` 0.5 with `pw_cv` unpatched the square
  shapes are the classic ±1 square bit for bit; note mode at a note's pitch
  equals hz mode at the same Hz; the readout never alters the wave.
