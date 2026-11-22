# Low-latency audio: the build plan (2026-11-22)

**Status: planned, not built, nobody has picked it up.** Matthew, after the
sink-drops work: "its clear that python's latency is too high while we wont
do anything about it doesn't mean we will stop with it ... document a build
plan for this module/upgrade ... someone may want it somewhere". So this is
the plan, for whoever wants it.

Measured on Matthew's laptop (Realtek speakers, Windows 11, 44.1 kHz,
sounddevice 0.5.5 / PortAudio V19.7.0, CPython 3.14.4) with silent real
streams. Anything marked **projected** was not measured. The probes are in
the side-session notes, `sink-drops/` (d1..d8), and the background is in
*Drops, and the ring's swing* in [MODULES.md](MODULES.md).

## Where the latency actually goes

The short version: most of it is not Python. It comes from the defaults.

The main stream opens with no device and no latency hint
(`NumpyBackend.start`, numpy_backend.py). On Windows that lands on MME at
sounddevice's 'high' latency. Each routed sink opens its own stream the same
way, on whichever host API its device name picks. Measured at block 512
(`d7_latency_hint.py`):

| host API | hint | output latency it reports | how the callbacks come |
|---|---|---|---|
| MME (the main stream today) | high | 209 ms | three blocks back to back (1536 frames) every ~35 ms |
| MME | low | 93 ms | two blocks back to back |
| DirectSound | high | 240 ms | one or two blocks at a time |
| DirectSound | low | 120 ms | one or two blocks at a time |
| WASAPI (shared) | high or low | 23 ms | one block at a time, evenly |

A buffered sink then adds two things on top of its own layer:

- **The cushion.** The governor holds the ring half full, and the ring must
  hold twice the swing (the bursts above, from both sides). That is 35 to
  90 ms on this laptop.
- **The stretch.** A governed sink runs the WSOLA engine (50 ms grains,
  overlap 2), which costs about 100 ms of constant latency.

What Python does cost is the **freeze**. While the GIL is held (a render, a
GC pass, the GUI), both streams stop. Afterwards each one catches up in a
burst. The probe held the GIL for 10 to 255 ms on purpose to imitate them.
A ring rides a freeze about as long as its cushion, so the cushion has to
cover the longest freeze as well as the swing.

### What changing the main stream did to the sink

`d8_main_hint.py` ran the real NumpyBackend with sounddevice's defaults
steered first, and a sink on `WASAPI: Speakers (Realtek(R) Audio)`,
device_block 512, buffer_size 1024 x buffers 6, governed. Each run had four
6 s phases: quiet, freezes, another program loading every core, quiet. One
run each, so it is worth repeating before building on it:

| main stream | main output latency | sink swing (quiet phase) | sink drops (whole run) | main underruns |
|---|---|---|---|---|
| MME, high (today) | 209 ms | 2,594 frames (59 ms) | 14 | 9 |
| MME, low | 93 ms | 10,764 frames (244 ms) | 1 | 28 |
| **WASAPI** | **23 ms** | **1,185 frames (27 ms)** | **0** | **0** |

MME at 'low' underran and made things worse. WASAPI cut the main output's
own latency by 186 ms. It also halved the sink's swing, because the
three-block render bursts were most of it.

## The budget, stage by stage

The sink path, from the render to the ears, on this laptop:

| | main output | buffered sink path | |
|---|---|---|---|
| Today, Matthew's sink (DirectSound, 2048 x 2) | 209 ms | 240 + 46 + 100 = ~386 ms, and it drops | measured |
| Today, enough ring (DirectSound, 2048 x 4) | 209 ms | 240 + 93 + 100 = ~433 ms | measured |
| Today, no code: sink on WASAPI, dev 512, 1024 x 6 | 209 ms | 23 + 70 + 100 = ~193 ms | measured |
| **Stage 1**: main on WASAPI, sink 1024 x 3 to 6 | **23 ms** | 23 + 35..70 + 100 = ~158..193 ms | swing measured, one run |
| **+ Stage 3**: resample instead of stretch | 23 ms | 23 + 35..70 = ~58..93 ms | projected |
| **+ Stage 4**: device side off the GIL | 23 ms | smaller cushion; freezes no longer burst the pull side | projected |

Stage 2 (the auto ring) doesn't lower the latency. It sizes the ring for
whatever the machine turns out to need.

## Stage 1: pick the main stream's host API (S, one session)

The biggest gain for the least code.

**Setting.** `main_host_api` in `settings.json`. It is machine-scoped, so it
must never ride in a patch, for the reasons in `settings.py`'s docstring.
`""` means the system default, which is today's behaviour.

**Backend.** `NumpyBackend` takes the host API name, and `start()` resolves
that host API's `default_output_device` and passes it as `device=` to
`sd.OutputStream`. The latency hint stays 'high'. On WASAPI 'high' and
'low' are the same 23 ms, and on MME 'low' underran.

- **Fail soft, and say so.** WASAPI in shared mode only opens at the rate
  Windows has the device set to. If the open fails, fall back to the system
  default and set a flag. The toolbar's host API readout
  (`_resolve_host_api`, `format_host_api`) already shows where the stream
  landed; add "(fell back)" to it. A silent fallback would be the same
  defect shape as the media-path one.
- **Duplex mic stream.** PortAudio wants input and output on the same host
  API. `_resolve_mic_input` must pick the mic on the chosen host API. If
  that fails, the duplex pair falls back as a whole: today's code drops to
  output-only, which would silence the mic for a reason the user can't see.

**UI.** A combo next to the buffer slider (`BUFFER_SLIDER_TAG`, app.py),
listing the host APIs that have an output device. Changing it while running
restarts the stream, the way the block-size slider does (`set_block_size`).

**Tests,** in the FakeSD style of `tests/test_sink_open_fallback.py`:

- untouched settings give exactly today's open call (no `device=`);
- a chosen host API passes its device index;
- a failed open falls back and raises the flag;
- the mic picks an input on the same host API;
- the setting round-trips through `settings.json`.

**Done means** the tests pass, and Matthew hears the main output on WASAPI
with the readout saying so.

## Stage 2: the auto ring (S, one session)

Scoped in the notes as follow-on 1:

- A `buffers` "auto" checkbox param, off by default, so untouched patches
  keep their ring.
- When `wanted_blocks()` asks for more, grow the ring in place under the
  lock, copying the queued samples in order. Cap it at 32 blocks.
- The governor refills to half over about a second. Never shrink while
  playing.
- Readout: `ring grew to N (auto)`.

Tests reuse `tests/test_sink_swing.py`'s driver (`_drive`, `LATE_PULL`).
Assert that a 4096 ring under the late-pull pattern grows to 3 blocks with
no drop after it grows, and that every queued sample comes out in order
across the grow.

## Stage 3: a resampling actuator for the governor (M, two sessions)

**Why.** The WSOLA stretch exists so the governor can make big ratio moves
without moving the pitch. With a ring that holds the swing (stages 1 and 2)
and the fill averaged over seconds, the governor should only have to follow
the drift between two crystal clocks. That is **parts per million, a
hypothesis to measure first.** At 100 ppm, a plain resampler moves the pitch
by 0.17 cents, which is inaudible. It needs no grains, and its latency is a
few samples instead of ~100 ms.

**Session A: measure.** On this laptop MME, DirectSound and WASAPI all
drive the same Realtek clock, so the drift there is about zero. The
governor may be correcting nothing but bursts today.

- Run two genuinely different devices, the laptop's speakers and a USB
  interface or headset, for ten minutes.
- Use a big ring and the governor in a measure-only mode, logging frames
  pushed against frames pulled.
- Result: the drift in ppm, and how much it wanders. If it is hundreds of
  ppm or wanders fast, rethink before session B.

**Session B: build.**

- A buffered-sink param, `actuator`: `stretch` (today's sound, the default)
  or `resample`.
- **Carried read position.** Today's per-block resample sets
  `m = round(frames * ratio)`, which quantises the ratio to 1/frames (0.2%
  at 512). That is far too coarse for ppm. Carry an integer-plus-fraction
  read position across blocks, keyed by absolute sample so the output is the
  same at every block size (see the block-size-exactness lessons: float
  phase accumulators are what broke it before).
- **Interpolator.** 4-point Hermite to start. Upgrade to windowed sinc only
  if a sine shows images.
- **A drift-only governor for this mode.** Average the fill over about 2 s,
  clamp the ratio to +-0.1% (+-1.7 cents), and slew-limit it so a correction
  never sounds like vibrato.

**Tests:**

- a sine's pitch stays within 0.5 cent at the clamp;
- output is identical at block sizes 64, 128, 512 and 1000;
- a simulated 100 ppm drift holds the fill near half for minutes of
  simulated time;
- the `stretch` actuator is bit-identical to today.

**Gain:** about 100 ms off every governed sink.

## Stage 4: the device side off the GIL (L, spike first)

Once the ring holds the swing, freezes are the only cause of drops left,
and they are Python's. There are two ways out. Try B first, because it is
cheap to find out.

**B. Free-threaded CPython (S to try, unknown to finish).** 3.14 makes the
free-threaded build officially supported (PEP 779), and the repo already
runs 3.14. Without the GIL, the device callback and the render stop waiting
on each other.

- The spike: install 3.14t, then check that numpy, scipy, sounddevice
  (cffi) and DearPyGui import and play.
- Check `sys._is_gil_enabled()` while playing. The interpreter turns the
  GIL back on for any extension that doesn't declare itself safe without it.
- DearPyGui is the likely blocker. If it holds the GIL, try running the GUI
  with the GIL and the audio in a separate process.
- One session answers it.

**A. A native device callback (L).** PortAudio calls a small C function that
copies from a lock-free single-producer single-consumer ring: memory owned
by numpy, plus two atomic counters. Python only pushes.

- sounddevice 0.5.5 exposes its cffi handles (`sd._lib`, `sd._ffi`).
  They are private API, so pin the version. Through them, `Pa_OpenStream`
  can take a C callback built with cffi's API mode.
- That needs a C compiler at build time. `pysynthrack.spec` would have to
  bundle the extension.
- The swing measure and the counters (`_track_swing`, `drop`, `late`) move
  into the C side and are read through the shared memory.
- numba is ruled out: it isn't installed, it's a heavy dependency, and it
  tends to lag new CPython releases.

**What either buys (projected):** during a freeze the device keeps playing
from the cushion and never bursts afterwards. Only the render side catches
up, so a freeze costs about half the headroom it costs today.

## Not planned: the render itself

What remains after stage 4 is the render's own time per block and its
jitter. The block-size slider already trades that: WASAPI's latency is about
two blocks, so main 256 would be about 12 ms, at a higher per-block overhead
(not measured). Going further means rendering in native code. The pyo
backend (`pyo_backend.py`) is the one C-engine path the repo has, and it
doesn't do routed sinks. A native render engine would be its own project.

## Decisions for whoever picks it up

1. **Stage 1's default.** Keep the system default and let the user choose,
   or try WASAPI first on Windows and fall back? Trying it first changes
   every patch's main output on first run, and a machine whose Windows mixer
   runs at 48 kHz would fall back every time. Lean: opt-in, with the
   readout saying "WASAPI: 23 ms" when it is there to pick.
2. **Stage 3's default actuator.** Lean: `stretch`, so saved patches keep
   their sound until someone has listened to `resample`.
3. **Stage 4's order.** Spike B (free-threaded) before building A.
4. **Repeat d8 before stage 1.** It was one run of 24 s per setting.
