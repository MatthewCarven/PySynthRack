# `sampler` — Sampler
> Pitched, gate-triggered playback of one audio file: per-voice playheads, one-shot / gated / looped, with region and slice control.

| Property | Value |
|---|---|
| Category | Sources |
| Reference class | `Sampler` — `src/pysynthrack/modules/sampler.py` |
| Reference renderer | `_render_sampler` — `src/pysynthrack/audio/renderers/physical.py` |
| Polyphony | Voice-aware: if `gate` or any CV input is a voice buffer, one independent playhead per slot of the input with the most slots; an input with fewer slots lends its first slot to the slots it lacks, and a mono input is shared by every slot (engine §5.4) — so a mono gate with an N-slot `pitch_cv` fires all N playheads at once, each at its own pitch. All-mono inputs → one playhead |
| Channels | Mono `out`, plus `out_l` / `out_r` carrying a stereo file's channels (all three identical for a mono file) |
| Latency | None — a hit sounds from its gate-edge sample |
| External resources | One audio file read from disk (`path`), decoded whole into memory in the background. WAV natively; mp3 / flac / ogg / m4a / video soundtracks need an optional ffmpeg (without it they are silent) |

## What it does
A sample-playback voice. Load a recording, say which note it is (`root`), and each
gate edge plays it at the pitch on `pitch_cv` — tape-style, speed and pitch move
together. With a polyphonic keyboard in front, each voice slot gets its own playhead:
a rompler, a mellotron (`loop` sustains a short recording while a key is held) or a
breaks slicer (`start_cv` re-slices the file on every hit).

## Inputs
| Port | Kind | Meaning, range & units | When unpatched |
|---|---|---|---|
| `pitch_cv` | cv | 1 V/oct, C4 = 0 V. Sets the playback rate (see Behaviour); read once per block as the block mean. | C4: the rate comes from `root` / `tune` / `fine` alone (exactly 1.0 at the defaults). |
| `gate` | gate | Rising edge (crossing above 0.5) starts a hit; in `gated` / `loop` the falling edge starts the release. Per voice. | Silence; all voices are reset. |
| `start_cv` | cv | Moves the hit's start: `clamp(start + start_cv_depth · cv, 0, 1)` of the file, using the value at the edge sample, latched for the hit. Per voice. | The hit starts at `start`. |
| `vel` | cv | Hit gain `max(0, vel)` at the edge sample, latched for the hit (later changes do nothing). No upper limit (2 = +6 dB); ≤ 0 is a silent hit (it still retriggers the voice, fading out what was sounding). Per voice. | 1. |

## Outputs
| Port | Kind | What it carries (range & units) |
|---|---|---|
| `out` | audio | The voice: a mono file as recorded, a stereo file as (L + R) / 2, × `level`. Mono, or one slot per playhead (see Polyphony). |
| `out_l` | audio | Stereo file: the left channel through the same playhead. Mono file: identical to `out`. |
| `out_r` | audio | Stereo file: the right channel. Mono file: identical to `out`. |

## Parameters
| Key | Type | Default | Range / options | Unit | What it does |
|---|---|---|---|---|---|
| `path` | path | `""` | absolute, or relative (resolved as in Behaviour) | — | The sample file. Empty, missing or undecodable → silence, never an error. |
| `root` | float | `60.0` | UI: note-name list C0…C8 (MIDI 12…108, stored as a number); engine clamps 0…127 | MIDI note | The note the recording is: playing it reads the file at exactly rate 1.0. A fractional value acts as fine tuning. |
| `tune` | float | `0.0` | −12…12 | st | Transposition on top. |
| `fine` | float | `0.0` | −50…50 | cents | Fine transposition on top. |
| `mode` | enum | `"one_shot"` | `"one_shot"`, `"gated"`, `"loop"` | — | What a gate means (Behaviour). Any other value acts as `"one_shot"`. |
| `start` | float | `0.0` | 0…1 | fraction of file | Region start (before `start_cv`). |
| `end` | float | `1.0` | 0…1 | fraction of file | Region end. `end` ≤ `start` silences the module. |
| `loop_start` | float | `0.0` | 0…1 | fraction of the hit's region | Loop start, measured from the hit's start to `end`. `loop` mode only. |
| `loop_end` | float | `1.0` | 0…1 | fraction of the hit's region | Loop end. At or below `loop_start` → no loop (the voice plays as `gated`). |
| `loop_xfade` | float | `10.0` | 0…100 | ms of file material | Seam crossfade length, clamped to the loop length. 0 = hard seam. |
| `attack` | float | `0.0` | 0…500 | ms | Linear declick ramp-in at each hit. Not an envelope. |
| `release` | float | `10.0` | 1…2000 | ms | Linear declick ramp-out after a gate fall (`gated` / `loop`). |
| `level` | float | `0.8` | UI: unbounded drag field; engine clamps 0…1 | × (linear) | Output level, all three outputs. |
| `start_cv_depth` | float | `1.0` | −1…1 | file fraction per CV unit | Scales `start_cv` (1.0: 0…1 CV sweeps the whole file). |
| `reverse` | bool | `false` | — | — | Play the region backwards. |
| `antialias` | bool | `false` | — | — | Read pitched-up playback (rate > 1) from band-limited octave copies instead of letting it alias. Never changes a read at rate ≤ 1. |

## Behaviour
- **Rate law.** `rate = 2^((60 + 12·cv − root + tune + fine/100) / 12)`, exponent limited to ±64
  octaves; a non-finite block mean reads as cv = 0. An octave up reads every other sample.
- **Pitch timing.** A new hit takes the current block's mean pitch. A sounding voice that is not
  releasing (one-shot voices included) adopts each block's pitch only after that block is rendered,
  i.e. one block late; a releasing voice keeps its last rate. A pitch step landing mid-block with
  its gate edge therefore plays the first two blocks of the hit at the blended block-mean pitch.
- **Modes.** `one_shot`: a rising edge plays the region to its end; falling edges are ignored; the
  voice stops dead at the region end (nothing is faded there). `gated`: as one-shot, but a falling
  edge starts the `release` ramp, then the voice stops. `loop`: `gated`, plus the playhead wraps from
  the loop end back to the loop start, so the voice sustains while held; material before the loop
  start plays once as the onset.
- **Region.** With N = decoded length in samples, a hit plays from `s` = (hit start)·N to `E` =
  `end`·N. Positions are not rounded (a non-integer start reads interpolated values). The hit's
  start is latched at the edge; edits to `end` and the loop fractions reach sounding voices at the
  next block. While `end` ≤ `start` the module outputs silence, sounding voices freeze (not reset)
  and resume when the region reopens, and gate edges are not seen.
- **Loop region.** `lo = s + loop_start·(E − s)`, `hi = s + loop_end·(E − s)`: moving `start` /
  `end`, or a `start_cv` hit, carries the loop along.
- **Seam crossfade.** Over the last X = round(`loop_xfade`·sr/1000) samples before `hi` (X ≤ loop
  length) the output is `(1 − w)·read(p) + w·read(p − (hi − lo))`, w rising linearly to 1 at `hi`,
  so the wrap lands on what was already sounding. A read before the file's first sample uses the
  first sample. Counted in file samples, so it spans the same material at any pitch. With
  `loop_xfade` 0, a unity-rate loop with integer bounds is an exact tiling of the file.
- **Reverse.** The same region at the same speed, backwards: starts at `E − 1`, runs down to `s`;
  a loop wraps from `lo` up to `hi`, the crossfade mirrored (just above `lo`, reading one loop
  later). Exact mirror at unity rate. The hit always starts at the end, so in reverse `start_cv`
  moves where it stops.
- **Slice edge cases.** A hit whose start lands at or past `E` is dropped; the sounding voice is
  left alone. A NaN (or −inf) `vel` gives a silent hit, but +inf is not guarded (the hit is
  non-finite; the bus scrub zeroes it). A NaN (or −inf) `start_cv` starts the hit at the file's
  beginning; +inf pushes the start to the file's end, so the hit is dropped.
- **Declick ramps.** `attack`: linear from 1/n up to 1 over n = round(`attack`·sr) samples (0 =
  none). `release`: linear to 0 over round(`release`·sr) samples (at least 1), then exact silence.
- **Retrigger.** An edge on a sounding voice (including one in its release) keeps the old
  playhead running for 2 ms under a linear fade-out — at its own rate, region, loop and velocity —
  while the new hit ramps in over max(`attack`, 2 ms). The fading tail restarts from full gain even
  when the voice was part-way through its release.
- **antialias.** Off: reading above unity folds high frequencies (classic sampler grit). On: reads
  above unity come from octave-spaced band-limited copies (up to 6; fewer for files under ~1024
  samples). An exact octave reads one copy (fold > 40 dB down); between octaves the two nearest
  copies crossfade by the fractional octave (fold attenuated, not removed: ~8 dB at a fifth); past
  the top copy the top copy is used. Reads at or below unity always use the original.
- **Neutral.** Played note = `root`, `tune` = `fine` = 0, `start` 0, `end` 1, `attack` 0, `level` 1
  → the output is the decoded file sample-for-sample (with or without `antialias`; per channel for
  stereo), exactly silent after the region end.
- **Loading.** A new or changed `path` is decoded whole in the background; the module is silent until
  it is ready. Audio is resampled to the engine rate at load; a WAV with more than two channels keeps
  the first two (other formats are downmixed to stereo); identical L/R counts as a mono file. Files
  over 120 s are truncated with a 10 ms fade-out at the cut. A failed load stays silent and is named
  once in the status bar. The loaded buffer is kept while the resolved path string is unchanged — a
  failed path is not retried until it changes.
- **Paths** resolve by the engine's media-path rule (engine §2): absolute as-is; relative against
  the patch folder, its parent, the working directory, then the install folder.

## Node UI
- `path`: text field plus **Browse...**, opening a file dialog filtered to audio/video files
  (.wav .mp3 .flac .ogg .m4a .aac .wma .mp4 .m4v .mov .mkv .webm .avi) or all files.
- `root`: dropdown of note names C0…C8; the choice is stored as its MIDI number. An unparseable
  name leaves the param unchanged and shows a status-bar message.
- `mode`: dropdown. `tune`, `fine`, `start`, `end`, `loop_*`, `attack`, `release`,
  `start_cv_depth`: bounded sliders with units in the labels (e.g. "loop_start (in region)",
  "attack (declick)", "start_cv_depth (file/unit)"). `reverse`, `antialias`: tickboxes.
- **Waveform face:** the loaded file's min/max envelope (mono sum, 200 columns) with `start` / `end`
  markers and, in `loop` mode, the loop markers placed inside the region (hidden if the region or
  loop is collapsed). Caption "no sample" when nothing is loaded, "<< reverse" when reversed.
  Repainted only when the file or a marker changes.
- Status bar on a failed load: "<module name>: could not load '<path as written>' - check the file
  exists (relative paths are looked up next to the patch, then in the folder you launched from)".

## Persistence
All parameters are saved; `path` is stored exactly as written (a relative path stays relative).
The audio itself is never stored in the patch — it is re-read from disk on load. Playheads and the
decoded buffer are runtime-only (the buffer survives a recompile while the resolved path is unchanged).

## Reconstruction notes
- Reference reads with 4-point cubic Hermite interpolation (exact at integer positions); the
  `antialias` copies are a per-octave half-band mip chain.
- Invariants pinned by tests: the neutral is exact; an octave up is exactly every other sample;
  block-size independent (exact at unity rate, to rounding otherwise); one active slot of a
  voice-buffer input matches the mono path; unity loop with `loop_xfade` 0 = exact tiling; unity reverse = exact
  mirror; a stereo file's L/R are exact per channel; loop params do not touch `one_shot` / `gated`.
