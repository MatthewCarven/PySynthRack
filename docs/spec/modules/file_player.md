# `file_player` — File Player
> Streams an audio file (or a video's audio track) into the patch as stereo, with transport, seek bar and a play queue.

| Property | Value |
|---|---|
| Category | Sources |
| Reference class | `FilePlayer` — `src/pysynthrack/modules/fileplayer.py` |
| Reference renderer | `_render_file_player` — `src/pysynthrack/audio/renderers/io.py` |
| Polyphony | Mono per channel (not voice-aware) |
| Channels | Stereo: file channel 1 → `left`, channel 2 → `right`; a mono file feeds both |
| Latency | None; a new track starts once loaded (streamed formats: ≈ 0.5 s decoded) |
| External resources | Audio/video files; an optional external decoder (ffmpeg, bundled or on PATH) for non-WAV formats |

## What it does
Plays a recording into the patch as sound or as a modulation source (e.g.
split it with `crossover`, rectify a band with `audio_to_cv`). One-shot or
looping, with tape-style transport, a seek bar, and an "Up next" queue that
auto-advances when a one-shot track ends.

## Inputs
None.

## Outputs
| Port | Kind | What it carries (range & units) |
|---|---|---|
| `left` | audio | File channel 1 × `gain`, at the engine sample rate; silence while idle, paused, disarmed or nothing is loaded. |
| `right` | audio | File channel 2 × `gain` (a copy of channel 1 for a mono file). |

## Parameters
| Key | Type | Default | Range / options | Unit | What it does |
|---|---|---|---|---|---|
| `path` | path | `""` | File path | — | Track to play, resolved by the engine's media-path rule (engine §2: absolute as-is; relative against the patch folder, its parent, the launch directory, then the install folder). Empty, missing or undecodable → silence (the patch still loads). |
| `gain` | float | `1.0` | UI 0…2; no engine clamp | × (linear) | Gain on both channels. |
| `loop` | bool | `false` | — | — | true: the track repeats seamlessly (wraps mid-block); false: plays once, then silence, parked at the end. |
| `armed` | bool | `true` | — | — | false: silence, and the playhead is held at 0:00 every block (seeks discarded); re-arming plays from the top. |
| `playing` | bool | `true` | — | — | false: pause — silence with the playhead held where it is (rewind/seek still apply); true resumes from there. Driven by Play/Stop. |
| `playlist` | list | `[]` | List of path strings | — | Queue of tracks to play after `path`, consumed from the front. Edited through the node's list, not typed. |

## Behaviour
- Formats: WAV is decoded natively; other files (mp3, flac, ogg, m4a, aac,
  wma, and the audio track of mp4/m4v/mov/mkv/webm/avi), and WAV encodings the
  native reader rejects, go through the external decoder if present, otherwise
  silence. Audio is resampled to the engine rate when the file's rate differs.
  Channels: mono → both outputs; more than two: WAV keeps the first two, decoder
  files are down-mixed to stereo.
- Loading runs in the background, started at compile and whenever `path`
  changes (picked up at the next block). A WAV plays once fully loaded; a
  streamed file starts from 0:00 once ≥ 0.5 s is decoded (or decoding is done).
  If playback catches up with the decoder the output holds (rest of the block
  silent) and resumes when more is ready — nothing is skipped. A loop plays
  straight on until the total length is known, then wraps.
- A `path` change (typing, Browse, queue advance) restarts from 0:00 on the new
  file. With an unchanged path, recompiles keep the loaded audio and playhead,
  so live cable edits do not interrupt playback.
- Stop audio rewinds every file player to 0:00 (looping and paused ones too);
  the next Start plays from the top without reloading.
- Rewind and seek are applied at the next block boundary, playing or paused.
  Seek target = fraction (clamped 0…1) × known length (the full length, or the
  decoded length while still decoding); seeking to the end finishes a one-shot.
- Queue (driven by the GUI, polled every frame): when a one-shot track runs off
  its end, or a track fails to load, the first queued path moves into `path`
  (leaving the list) and plays from 0:00; an empty queue leaves the player
  parked. With audio running, an empty `path` and a non-empty queue start the
  first queued track automatically. A looping healthy track never ends, so the
  queue waits (a failed track is still skipped).

## Node UI
- `path` text field with **Browse...** (file picker filtered to the audio/video
  types above, plus `.wav` and all files); `gain` slider 0…2; `loop`, `armed`,
  `playing` checkboxes (`playing` mirrors the transport buttons).
- Transport row: **|<** rewind to 0:00, **Play**, **Stop** (pause in place),
  **>>|** skip to the next queued track (no-op on an empty queue), and an
  `m:ss / m:ss` elapsed/total readout (minutes uncapped; total = decoded length
  while decoding; `0:00 / 0:00` when nothing is loaded; elapsed clamps to total).
- Seek bar (0…1, no number): the thumb follows the playhead; while dragged it
  follows the mouse, and the seek happens on release (a quick click counts).
- Queue panel: `Up next (plays then leaves the list):` list showing four rows
  (`1. name`, `2. name`, …), **Add to list...** (same picker; appends),
  **Remove** (selected row), **Clear** (empties the queue; the current track
  keeps playing).
- Status-bar notes include `Selected: <file>`, `Queued N file(s) - M in the
  list`, `Queue -> <file>`, `Skipped unreadable <a> -> <b>`, `Queue empty -
  nothing to skip to`. A failed load with no queue is reported only on the
  console.

## Persistence
All parameters are saved, including `playing` (a patch saved paused reloads
paused) and the remaining queue (tracks that have started are gone from it).
Playhead, loaded audio and pending seeks are runtime-only.

## Reconstruction notes
- Reference: native WAV reader with polyphase resampling; other formats piped
  through ffmpeg (stereo, engine rate) and consumed progressively.
- Invariants pinned by tests: mono duplicated; resampled to the engine rate;
  one-shot plays then falls silent; loop wraps seamlessly; gain scales both
  channels; disarm silences and parks; missing path → stereo silence; path
  change reloads and restarts; Stop rewinds; pause holds then resumes; rewind
  while paused lands silently; seek clamps its fraction and seeking to the end
  reports finished; the prebuffer gate; an underrun holds then resumes without
  skipping; the readout total grows while decoding; the queue advances once per
  finished track, skips a bad file, kick-starts only while running.
