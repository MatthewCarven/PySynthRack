# `buffered_specific_speaker_output` — Buffered Specific Speaker Output
> Device-pinned stereo sink with its own output block size and cushion, a live ring readout, and a ring governor.

| Property | Value |
|---|---|
| Category | Outputs |
| Reference class | `BufferedSpecificSpeakerOutput` — `src/pysynthrack/modules/output.py` |
| Reference renderer | none of its own — drained by the engine's speaker pass (`src/pysynthrack/audio/numpy_backend.py`) |
| Polyphony | As `stereo_speaker_output` (audio summed, `pan_cv` / `width_cv` averaged over their slots); `ratio_cv` is reduced to one value per block (mean over all its slots and samples) |
| Channels | Stereo out (mono / stereo modes as `stereo_speaker_output`); `fill` is a mono CV |
| Latency | Default device: none. Named device: the ring's queued audio — it opens half full, i.e. `buffers/2 × buffer_size` samples (186 ms at 2048 × 8, 44.1 kHz), then moves with the two clocks. While governed, plus a constant ≈100 ms (measured 93–112 ms, by main block size) for the pitch-preserving stretch. None of it is compensated |
| External resources | A named playback device: its own stereo output stream at this sink's block size |

## What it does
`specific_stereo_speaker_output` with a cushion you choose. The stream to the
named device runs at its own block size (`buffer_size`, up to 8192 — sizes the
global buffer never offers) behind a ring of `buffers` such blocks, so a flaky
USB/Bluetooth monitor can ride a big cushion while the main mix stays tight
(or a tight cue feed can run off a sluggish main buffer). The node shows how
full the ring is and counts trouble. `fill` (out) and `ratio_cv` (in) let a
patch hold the ring steady by stretching what the sink pushes — pitch
preserved — and `auto_govern` runs that regulator internally, no cables.

## Inputs
| Port | Kind | Meaning, range & units | When unpatched |
|---|---|---|---|
| `in_l` | audio | As `stereo_speaker_output` (left / only source). | As `stereo_speaker_output`. |
| `in_r` | audio | As `stereo_speaker_output` (cabling selects stereo mode). | As `stereo_speaker_output` (mono mode). |
| `pan_cv` | cv | As `stereo_speaker_output`: `p = clamp(pan + cv_depth · cv, −1, 1)`, per sample. | Pan is exactly `clamp(pan, −1, 1)`. |
| `width_cv` | cv | As `stereo_speaker_output`: width modulation, per sample, stereo mode only. | Width is exactly `clamp(width, 0, 2)`. |
| `ratio_cv` | cv | Governor command: target stretch ratio `1 + ratio_depth · cv` from the block mean (non-finite reads as 0), clamped 0.5…2. A cable here overrides `auto_govern`. Acts only while routed to a named device. | `auto_govern` decides: off → ungoverned, the push is exactly the rendered block; on → the built-in controller. |

## Outputs
| Port | Kind | What it carries (range & units) |
|---|---|---|
| `fill` | cv | Ring fill fraction, 0 (empty) … 1 (full), constant over each block and one block old, averaged over one device period (see Behaviour). Exactly `0.5` whenever the sink has no open stream of its own (default device, transport stopped, failed open). Cables leaving it never impose render order, so a `fill → … → ratio_cv` loop is legal and adds no late cable elsewhere. |

## Parameters
| Key | Type | Default | Range / options | Unit | What it does |
|---|---|---|---|---|---|
| `gain` | float | `1.0` | UI 0…2; engine does not clamp | × (linear) | As `stereo_speaker_output`. |
| `pan` | float | `0.0` | UI −1…1; engine clamps −1…1 | position | As `stereo_speaker_output`. |
| `width` | float | `1.0` | UI 0…2; engine clamps 0…2 | × side level | As `stereo_speaker_output`. |
| `cv_depth` | float | `1.0` | UI 0…2; engine does not clamp | knob units per CV unit | As `stereo_speaker_output`. |
| `device` | string | `""` | As `specific_stereo_speaker_output` | — | Target device. `""` = master bus, where every buffer and governor parameter is inert. |
| `buffer_size` | int | `512` | UI dropdown 64, 128, 256, 384, 512, 768, 1024, 2048, 4096, 8192; engine takes any integer, clamped 16…8192 (non-numeric → the global block size) | samples | The ring's block: ring = `buffers × buffer_size`. Also the block asked of the device while `device_block` is `"auto"`. |
| `device_block` | enum | `"auto"` | `"auto"` or a block size (UI: the same stops as `buffer_size`); engine: `"auto"`, empty or non-numeric → follow `buffer_size`; numbers clamped 16…8192 | samples | Block asked of the device, apart from the ring. When it differs from `buffer_size` the ring never holds less than two device blocks. |
| `buffers` | int | `8` | UI slider 2…32; engine clamps 2…32 (non-numeric → 8) | blocks | Ring length in `buffer_size` blocks. The ring opens half full, so cushion = latency ≈ `buffers/2 × buffer_size`. |
| `ratio_depth` | float | `0.25` | UI 0…1; engine does not clamp (the resulting ratio is clamped 0.5…2) | ratio per CV unit | Scales `ratio_cv`: cv ±1 pushes 25% more/fewer samples at the default. |
| `auto_govern` | bool | `false` | `true` / `false` | — | With `ratio_cv` unpatched, run the built-in governor: target `1 + 0.5 · (0.5 − fill)`. |

`device_block` is stored either as the string `"auto"` or as a JSON integer.

## Behaviour
- **Signal path:** identical to `stereo_speaker_output`. With `device` empty
  the sink is bit-identical to it on the master bus, `fill` reads 0.5 and
  `ratio_cv` / `auto_govern` do nothing.
- **Routing and sharing:** as `specific_stereo_speaker_output`, except routed
  sinks share a stream — one summed bus, one ring, identical readouts — only
  when `device`, the clamped `buffer_size`, the resolved `device_block` and
  `buffers` all match. A `specific_stereo_speaker_output` shares with this
  sink only when `buffer_size` equals the global block size, `device_block`
  is auto (or equal) and `buffers` is 8.
- **Ring:** capacity = `max(buffers × buffer_size, 2 × device_block)` samples
  (the second term only when `device_block` is set apart), and at least 8192
  if only the host's own block size would open. It opens **pre-filled with
  half its capacity of silence**, so the first sound arrives after
  `capacity/2` samples. Device runs ahead → missing samples play as silence;
  a push that overflows discards the oldest unread samples; a single push
  larger than the ring keeps only its newest `capacity` samples.
- **Device block fallback:** as `specific_stereo_speaker_output` (halving to
  256, then host-chosen), starting from the resolved `device_block`; the
  ring keeps its size.
- **Live changes:** `device`, `buffer_size`, `device_block` and `buffers`
  apply live, rebuilding only this stream (re-primed half full: a gap of half
  the ring on that device); a rebuild on the same device closes the old
  stream before opening the new one. While stopped they apply at next Start.
- **Governor:** active while routed to a named device and either `ratio_cv`
  is cabled (wins) or `auto_govern` is on. Otherwise the push is
  bit-identical to the ungoverned path. Governor state (smoothed ratio,
  stretch) is discarded whenever a routed sink has neither engaged, and at
  Stop; a trip to the master bus alone keeps it (reference quirk).
  - Target: cabled → `1 + ratio_depth · mean(ratio_cv)`; auto →
    `1 + 0.5 · (0.5 − fill)`, the same loop as the patch
    `fill → cv_offset(−0.5) → cv_scale(−2) → ratio_cv` at the default depth.
    Clamped to 0.5…2.
  - Smoothing, once per block: `ratio ← ratio + 0.2 · (target − ratio)`,
    starting from 1.0 (settles in about a dozen blocks — ~0.15 s at 512
    samples / 44.1 kHz).
  - Each block of `frames` samples is pushed as `round(frames · ratio)`
    samples (at least 1): above 1 refills a low ring, below 1 drains a full
    one. The stretch **preserves pitch**, and left and right are always
    spliced at the same point, so the sides cannot drift apart.
  - The stretch stays in circuit while governed, even at ratio 1. Engaging
    it inserts about 100 ms of silence (its delay filling); disengaging
    drops the audio held in it. The pushed block is clipped to ±1.
  - Sign: a low ring needs a positive CV, so a patched governor must invert
    (offset −0.5, then negative gain); positive gain runs away to an empty
    or pinned-full ring.
  - Several governed sinks on one shared stream: the last in patch order sets
    the ratio, and it stretches the whole shared bus.
- **`fill` averaging:** the mean of the last `round(device period / render
  block)` per-block readings (at least 1), where the device period is the
  device block actually running (or the host's last callback size). This
  flattens the sawtooth of a big device block pulled under small render
  blocks; the readout's percentage shows the raw ring.
- **Stop:** closes the stream; counters, swing, the governor's ratio and the
  stretch reset. The next Start opens a fresh half-full ring at ratio 1.

## Node UI
- Controls: as `stereo_speaker_output` for the first four; `device` dropdown
  + **Refresh** as `specific_stereo_speaker_output`; dropdowns for
  `buffer_size` and `device_block` (an off-list saved value is shown snapped
  to the nearest stop, ties to the smaller); an integer slider for
  `buffers`; a drag field for `ratio_depth` ("x/unit"); a checkbox for
  `auto_govern`.
- **Ring readout**, refreshed every GUI frame:
  - `buffer: idle` (grey) — no stream of its own (stopped, `device` empty);
  - `buffer: could not open the device` (red) — no block size opened;
  - live, green (amber for 1.5 s after any counter rises):
    `buffer P% (queued/capacity)  under U  drop D  late L` then
    `queued Q of C ms  dev block B = T ms` (`dev block auto` when the host
    picks). `under` = device callbacks the ring could not fully serve
    (counted from the first callback, the ring being primed); `drop` =
    pushes that lost audio; `late` = callbacks the device's own audio layer
    flagged as output underflow (a stutter below the ring). All cumulative
    since the stream opened.
  - extra line `device block B - A would not open` after a fallback from A;
  - extra line `ring short: swing S ms - try buffers N` (`raise buffer_size`
    when N > 32). Swing = the widest the fill moved within any 0.5 s of
    device pulls after the stream's first second, measured without clipping
    and skipping windows with a stall (a gap over 100 ms, or four blocks if
    longer, between pushes or between callbacks). N = `ceil(2 · swing /
    buffer_size)`, at least 2; shown only while `2 · swing > capacity`.
- Status bar: fallback / failed-open messages as
  `specific_stereo_speaker_output` (adding "the ring is still sized for R").

## Persistence
All ten parameters are saved. Ring contents, counters, swing, the smoothed
ratio and the stretch state are runtime-only.

## Reconstruction notes
- Reference actuator: a pitch shift up by the ratio (waveform-similarity
  overlap-add, 50 ms grains, one splice search for both sides), then a linear
  resample to `round(frames · ratio)` samples.
- Invariants pinned by tests: empty `device` is bit-identical to
  `stereo_speaker_output` at any `buffer_size`; stream keys follow
  `buffer_size` (clamped 16…8192, float coerced, junk → global block); two
  sizes on one device split, matching sizes share with the plain specific
  sink; the stream opens at the sink's size (2048/4096/8192 included, ring
  8 × size by default); `fill` is 0.5 with no stream; unpatched `ratio_cv`
  pushes exactly `frames` and keeps no governor state; cv ±1 converges to
  `frames · 1.25` / `· 0.75`; ratio clamps at 2×; the first governed block
  moves one smoothing step (1.05 for target 1.25); a converged 1.25 stretch
  keeps a 1 kHz sine at 1 kHz; auto matches `1 + 0.5 · (0.5 − fill)`; a
  cable overrides auto; the ring counts drops and only post-priming
  underruns, and Stop resets them.
