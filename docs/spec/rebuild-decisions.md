# Rebuild decisions

> Deliberate departures from the Python reference for the C# / C++ rebuild, decided as we go.

The rest of this spec describes the reference as it behaves. Where an entry
here changes something, the entry wins for the rebuild. Module files still
describe the reference's ports, so read them through these entries.

Entries are numbered R1, R2 … (R for rebuild), so they don't collide with
the D-numbered decisions in older design notes such as
`docs/output-device-scope.md`.

## R1 — Gate ports become cv ports, with a threshold pair on each module

**Status:** decided 2026-11-27 (Matthew), with every point settled.

**Scope:** the rebuild only. The Python reference keeps its `gate` kind.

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
- **On the node**, the pair shows as two small fields next to the gate
  jacks, preset to the defaults.
- **Three wire colours: audio, cv and gate** (Matthew). The port keeps a
  "gate" role tag that is used for display only; cabling ignores it. A
  cable takes the colour of its source jack's role. Every gate and
  trigger wire shares the gate colour, the clock's and its dividers'
  included, so timing wires stand apart from cv and audio. There is no
  separate clock colour.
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

### The clock under R1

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

### Settled

1. **Scope:** the rebuild only. The Python version keeps its `gate`
   kind, so its 42 modules and their tests stay as they are.
2. **On the node:** two small fields next to the gate jacks, preset to
   0.6 and 0.4.
3. **Wire colours:** one colour for every gate and trigger wire, clocks
   included, distinct from cv and audio.

## R2 — Several audio devices at once, mixed in one patch

**Status:** decided 2026-11-27 (Matthew).

**Scope:** the rebuild.

**Why.** The reference opens one main stereo output and one input device
(1–2 channels, chosen by the first `mic_input`). It adds an extra stereo
stream for each routed speaker sink (engine §6.6). Matthew wants several
multi-channel devices in one patch, for example three 4-channel inputs and
one or two outputs, all mixed together.

### What it is

- **Device modules.** There is one input module and one output module per
  audio device. Channel jacks open as they are needed: there is always one
  spare jack beyond those in use (4 connected, 5 shown), up to the device's
  channel count as the device reports it (2 if it can't say), at most 8.
- **One timing source drives the patch.** Each time it ticks, the whole
  patch renders one block. Every module renders once per block, so a clock
  nobody hears keeps time and every channel stays sample-aligned.
- **Every other device follows through its own buffer.** A resampler nudges
  that device's audio slightly faster or slower so its buffer holds a
  steady fill. Nothing drops out or runs dry. The cost is a fixed delay of
  a few milliseconds per following device.
- **Timing across devices.**
  - Channels on one device are sample-aligned.
  - Channels on different devices sit a steady few milliseconds apart; a
    delay trim per device can close the gap.
  - Mics recording the same source belong on one interface.
- **Inside the patch**, every channel is an ordinary signal, and mixing is
  ordinary patching.
- **Audio system: WASAPI**, which opens any number of devices at once.
  ASIO normally allows one device at a time.
- **Clock measurements.** Every device callback is timestamped
  with the processor's high-resolution counter. That measures each device's
  real sample rate and timing jitter against one neutral reference, which
  is still relative to the motherboard's crystal.
  - A readout shows the figures.
  - The resamplers use them to lock on quickly.
  - They diagnose drops without hand measurement.

### What sets the timing (decided)

- **Any audio device, picked per patch.** The default is the main output.
  Its hardware calls back once per block, which is the steadiest heartbeat
  a PC offers for audio, and that device needs no resampler.
- **The processor clock is the referee**, not the timing source: it
  timestamps every device callback (the clock measurements above).
- **The processor clock as the timing source is left out of the first
  version.**
  - Every device, the main output included, would then need a resampler.
  - Rendering would run on a timer. Windows wakes timer threads late by a
    millisecond or more under load, and riding that out takes extra
    buffering.
  - The counter is no more accurate than a sound card's crystal: both
    typically sit within ±20–50 ppm. The RTC is the 32 kHz watch crystal
    that keeps the date while the PC is off, and it isn't used for fine
    timing.
  - At 44.1 kHz, devices drift apart by about 1–2 samples a second
    whichever one leads.
  - Matthew wants to talk this through together with related clock ideas
    (TODO.md, *Plan together first*).

### Builds on

The Python version's output-device design (`docs/output-device-scope.md`,
decided 2026-11-20, not built) settled several things that carry over:
- one module per device, owning that device's buffer;
- channels as the device reports them;
- a second module claiming the same device is refused.

Following devices are corrected by varispeed, that note's "bend" actuator.
At drift of ±50 ppm the pitch moves by under a tenth of a cent, so the
note's pitch-preserving "hold" actuator isn't needed for drift.

## R3 — The rebuild is written in C# (.NET 10)

**Status:** decided 2026-11-27 (Matthew).

**Where:** `C:\Users\Admin\Desktop\-=Programming=-\CSynthRack`.

**Why C# over C++:**
- **It fits the current setup.** The .NET SDK looks already installed, and
  no C++ compiler toolchain is needed.
- **It is quicker to work in.** It is closer to Python in feel, and the
  debugging is friendlier.
- **It is fast enough,** given the real-time rule below.

**Consequences:**
- **The real-time rule.** Code on the audio thread never allocates, never
  takes a lock and never does I/O. Allocation is what lets the garbage
  collector pause playback, so buffers and per-voice state are created
  before audio starts and reused.
- **Target .NET 10**, the current long-term-support release, supported
  through November 2028. Support for .NET 8 and 9 ended on 10 November
  2026.
- **Libraries to confirm when the skeleton is built:**
  - NAudio for WASAPI and several devices at once (R2);
  - ImGui.NET plus an imnodes binding for the node editor. These are the
    same Dear ImGui and imnodes libraries DearPyGui is built on, so the
    editor can match the current one.
- **C++ stays possible later.** The spec is language-neutral.
