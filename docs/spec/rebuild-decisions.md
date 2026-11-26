# Rebuild decisions

> Deliberate departures from the Python reference for the C# / C++ rebuild, decided as we go.

The rest of this spec describes the reference as it behaves. Where an entry
here changes something, the entry wins for the rebuild. Module files still
describe the reference's ports, so read them through these entries.

## D1 — Gate ports become cv ports, with a threshold pair on each module

**Status:** decided 2026-11-27 (Matthew). Three points are still open; they
are listed at the end of this entry.

**Why.** In the reference a `gate` port takes only gate cables. A CV such as
an LFO, an envelope follower or a sequencer lane can trigger something only
through the `schmitt` module. In hardware modular a gate is just a voltage,
so any CV can clock or trigger anything. Every reference gate is already a
full-rate float stream that counts as high above 0.5 (engine §3.2), so the
separate kind adds nothing beyond the refused cable.

### What changes

| | Reference | Rebuild |
|---|---|---|
| Port kinds | `audio`, `cv`, `gate` | `audio`, `cv`. Every gate port (65 inputs, 50 outputs) becomes `cv`. |
| Cabling | gate to gate only | Any cv to any cv. Audio stays separate. |
| When an input counts as high | Sample > 0.5, fixed | Set by the module's threshold pair: high once the input rises above `gate_high`, low again once it falls below `gate_low`. |
| Voice buffer into a mono gate input | Rows summed, then > 0.5 | Each row is compared on its own; the input is high while any row is high. |
| Voice-aware gate input | Each row > 0.5 | Each row keeps its own high/low state against the module's pair. |

- **Two new parameters** go on every module with a gate input (42 modules):
  `gate_high`, default `0.6`, and `gate_low`, default `0.4`, in CV units.
  They work like the `schmitt` module's `high` and `low`:
  - the state goes high on the first sample above `gate_high`, and low on
    the first sample below `gate_low`; both comparisons are strict;
  - between the two thresholds the state holds;
  - `gate_low` is taken as min(`gate_low`, `gate_high`).
- **One pair per module** covers all of its gate inputs. 28 of the 42 have a
  single gate input. Most of the other 14 pair a clock with reset, run or
  reverse. Per-input pairs are not planned unless a real patch needs one.
- **What the pair does.** It sets where each gate starts and ends on the
  incoming signal. The gap between the two stops a slow or noisy CV from
  chopping one gate into several.
- **Non-finite samples.** NaN counts as low (as in the reference), +inf as
  high, −inf as low.
- **Edges.** A trigger is the state's low-to-high transition. A retrigger
  needs a fall below `gate_low`, then a rise above `gate_high`. Before a
  module's first block the state is low (unchanged from the reference).
- **Gate outputs** still emit exactly 0.0 / 1.0. Because they are cv now,
  they can also drive ordinary cv inputs: a clock stepping a filter, or a
  gate opening a VCA.
- **On the node**, the pair is shown (layout: open point 2).
- **Gate wires get their own colour** (Matthew). The port keeps a "gate"
  role tag that is used for display only; cabling ignores it. A cable
  takes the colour of its source jack's role, so wires from the clock and
  the other gate and trigger outputs stand out from cv wires. Open point 3
  covers whether clock wires get a colour of their own.
- **`schmitt` stays.** It is still the way to make one clean gate from a CV
  with its own thresholds and feed it to several modules.

### What stays

- **Port names and parameter keys** (`gate`, `trig`, `clock`, `reset` …).
  Patch files store cables by module id and port name, never by kind, so
  every existing patch loads. Old patches have no `gate_high`/`gate_low`, so
  they get the defaults.
- **Timing.** With clean 0/1 gates, the default pair switches on exactly the
  same samples as the reference's "> 0.5", so existing patches sound the
  same.
- **`audio` stays its own kind.** Many cv inputs are read once per block as
  an average (engine §3.5), so audio patched into one would average out to
  almost nothing. Refusing that cable prevents a silent mistake.

### The clock under D1

- **A short "blip" needs nothing new.** `clock` already sends evenly spaced
  0/1 pulses, and `pulse_width` sets how long each one lasts (UI 0.01…0.99
  of the period). A blip is just a small `pulse_width`: 0.01 at the default
  8 Hz is 1.25 ms.
- **Its output becomes cv**, like every other gate output. It can clock
  anything with a gate input and also drive ordinary cv inputs. Its wire
  is drawn in the gate colour, so clock lines stay easy to follow.
- **The default `pulse_width` stays 0.5.** In the shipped examples, 36
  clock cables depend on how long each pulse stays high, not just when it
  starts:
  - `adsr.gate` 12, `logic.a` 9, `chord.gate` 7, `cv_recorder.rec` 3;
  - one each for `freeze.freeze`, `granular.freeze`, `rotary.fast`,
    `resampler.brake` and `clock.run`.
  A blip there would turn held notes into plucks.
- **Catch: blips into once-per-block cv inputs.** Most modulation inputs
  read a cv once per block and average it, so a short blip arrives
  shrunken. A 1 ms blip in an 11.6 ms block (512 samples at 44.1 kHz)
  arrives at under a tenth of its height. For modulation, use a wider pulse
  or a per-sample input.

### Open points

1. **Rebuild only, or try it in the Python first** to get the feel?
   Recommended: rebuild only. Retrofitting the Python touches 42 modules'
   renderers, the node UI and their tests.
2. **How the pair shows on the node:** two small fields beside the gate
   jacks, or tucked into an expandable section.
3. **Clock wires:** the same colour as every other gate wire, or a colour
   of their own? A colour of their own needs a separate "clock" role on the
   clock-type outputs (`clock`, `clock_divider` …).
