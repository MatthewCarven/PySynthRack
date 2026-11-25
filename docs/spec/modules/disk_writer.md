# `disk_writer` — Disk Writer
> Records its input to a 16-bit WAV file: mono, or one two-channel file when `in_r` is patched.

| Property | Value |
|---|---|
| Category | Outputs |
| Reference class | `DiskWriter` — `src/pysynthrack/modules/diskwriter.py` |
| Reference renderer | `_render_disk_writer` — `src/pysynthrack/audio/renderers/io.py` |
| Polyphony | Mono per side: a voice-buffer input is summed over its slots before recording (each side on its own, so the two sides' slot counts never interact) |
| Channels | Mono WAV of `in`; or, with `in_r` cabled, a 2-channel WAV (`in` = left, `in_r` = right) |
| Latency | None: a take's file starts with the very block that opened the take |
| External resources | One WAV file per take on disk (relative names land in the recordings folder, `<Music>/PySynthRack/`, engine §2); disk writes never stall the audio |

## What it does
A tape recorder at the end of a patch: audio in, a file on disk, nothing out.
While armed, every transport run is a take. Takes overwrite one file by
default (no prompts mid-performance), or each get a fresh timestamped file
with `timestamp`. A stereo source recorded through one writer (`in` +
`in_r`) can never have its channels slip out of step.

## Inputs
| Port | Kind | Meaning, range & units | When unpatched |
|---|---|---|---|
| `in` | audio | The signal to record (the left channel in stereo); nominally ±1. | With `in_r` cabled: the left channel records silence. Otherwise nothing is recorded — no take opens, and an open take writes nothing (the gap is skipped, not filled) until a source returns. |
| `in_r` | audio | Right channel. Cabling it makes the take a 2-channel WAV. | The take is a mono WAV of `in`. |

## Outputs
None.

## Parameters
| Key | Type | Default | Range / options | Unit | What it does |
|---|---|---|---|---|---|
| `path` | path | `"recording.wav"` | Any file name or path (free text) | — | Where takes land. Relative (sub-folders allowed) → inside the recordings folder; absolute or `~`-rooted → exactly as given; empty → `recording.wav`. No extension is added to a typed name. |
| `armed` | bool | `true` | `true` / `false` | — | Off: input ignored and no file opened; switching off mid-take closes the take. Switching back on starts a new take. |
| `timestamp` | bool | `false` | `true` / `false` | — | On: each take writes a new file `<stem>_YYYY-MM-DD_HH-MM-SS<ext>` (local time at take start); if that name exists, `_2`, `_3` … is appended to the stem. Off: every take overwrites `path`. |

## Behaviour
- **Format:** 16-bit PCM WAV at the engine's sample rate; each sample is
  `trunc(clamp(x, −1, 1) · 32767)` (truncation toward zero; −1.0 → −32767,
  never −32768). ±inf records as full scale. NaN is not sanitised; the
  reference writes 0 for it.
- **Take start:** the first block in which the writer is armed and receives
  signal (`in` delivers, or `in_r` is cabled and either side delivers).
- **New take** (the previous one is closed first): after a transport
  Stop/Start, on re-arming, on a `path` change, on toggling `timestamp`, and
  on patching or unpatching `in_r` (the channel count is fixed per take).
  With `timestamp` off a new take overwrites the same file.
- **Take end:** transport Stop, disarm, a new take, or the module leaving the
  patch (including loading another patch). Everything already queued is
  written before the file is finalised, so the last block always lands. A
  graph edit that keeps the writer does not interrupt the take.
- **Stereo:** both channels are written as one frame stream; a missing side
  records silence.
- **Never stalls the audio:** up to 64 blocks (≈0.74 s at 512 / 44.1 kHz) wait
  for the disk; beyond that whole blocks are dropped — both channels together
  in stereo — and counted per take. A dropped block is a gap: later audio
  sits earlier in the file than it was played.
- **Folders:** the recordings folder is `<Music>/PySynthRack/`, where
  `<Music>` is the OS-reported Music folder on Windows (honouring a moved or
  synced one), else `~/Music`; the environment variable
  `PYSYNTHRACK_RECORDINGS_DIR` replaces the whole folder. Folders are created
  as needed only inside the recordings folder; anywhere else the target
  folder must already exist.
- **Status bar:** as each take opens, `Recording -> <full path>`; if the file
  cannot be opened, `Recording FAILED - cannot open <path>: <reason>`. Such a
  take records nothing, and its dropped count climbs once 64 blocks are
  waiting.

## Node UI
- `path`: a text field (its tooltip names the recordings folder on this
  machine) plus **Browse...** — a save dialog with a `.wav` filter, opening
  in the folder the writer currently targets if it exists, else in the
  recordings folder (created on click), with the current file name filled
  in. A pick inside the recordings folder is stored relative (forward
  slashes), so the patch records "into Music" on any machine; a pick
  elsewhere is stored absolute; a picked name with no extension gets `.wav`.
  The status bar then says `Recordings will go to: <path>`.
- `armed` checkbox; `timestamp` checkbox labelled "timestamp (new file per
  take)".
- Take readout: `rec: idle` (grey) with no take open; `rec: mono, dropped N`
  or `rec: stereo, dropped N` while recording — green at 0, red (for the rest
  of the take) once any block has been dropped.

## Persistence
`path` (as stored: relative or absolute), `armed` and `timestamp` are saved.
Takes, queued audio and drop counts are runtime-only.

## Reconstruction notes
- Invariants pinned by tests: disarmed, or armed but unpatched, writes no
  file; 10 blocks of 512 give exactly 5120 frames, mono, 16-bit, engine rate;
  a mid-take `path` change gives two files of 5 blocks each; disarming closes
  the file; a patch swap closes the writer; stereo files match
  `trunc(clamp(x) · 32767)` per channel; a missing side is silent; `in_r`
  unpatched is the mono writer; stereo drops take both sides together and the
  count resets per take; patching `in_r` mid-take starts a new take; the
  relative / absolute / empty path rules, timestamp names and `_2` stepping;
  Browse stores relative inside the folder and absolute elsewhere.
