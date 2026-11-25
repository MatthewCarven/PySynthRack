# `convolver` — Convolver
> Convolution reverb / cabinet: convolves the input with an impulse-response file; a stereo IR gives a stereo pair.

| Property | Value |
|---|---|
| Category | Effects |
| Reference class | `Convolver` — `src/pysynthrack/modules/convolver.py` |
| Reference renderer | `_render_convolver` — `src/pysynthrack/audio/renderers/spectral.py` |
| Polyphony | Mono: a voice buffer on `in` is summed to one signal first (convolution is linear, so this equals convolving each row and summing) |
| Channels | Mono in → stereo out: the IR's left channel → `out_l`, right → `out_r`; a mono IR gives identical outputs |
| Latency | One block (B = the current block size) on wet and dry alike; `predelay` adds wet-only delay on top |
| External resources | The IR audio file named by `path`, loaded whole in the background |

## What it does
Stamps a scaled copy of the whole impulse response (IR) onto every input
sample and sums the overlaps, so the input sounds as if played through the
room, hall, plate, spring tank or speaker cabinet the IR was recorded from.
`predelay` and `tone` shape the wet only; `mix` blends it with the
latency-matched dry. Until an IR has loaded, the module is a transparent
insert.

## Inputs
| Port | Kind | Meaning, range & units | When unpatched |
|---|---|---|---|
| `in` | audio | Signal to convolve. | Read as silence: a tail already in flight rings out, then silence. |

## Outputs
| Port | Kind | What it carries (range & units) |
|---|---|---|
| `out_l` | audio | `(1 − mix) · dry_d + mix · wet_L`, where `dry_d` is the input delayed one block. |
| `out_r` | audio | `(1 − mix) · dry_d + mix · wet_R`; identical to `out_l` for a mono IR. |

## Parameters
| Key | Type | Default | Range / options | Unit | What it does |
|---|---|---|---|---|---|
| `path` | path | `""` | An audio file path (media-path rules) | — | The IR: a WAV, or with ffmpeg available anything it decodes (mp3, flac, ogg, m4a, a video's audio track). Empty, missing or unreadable → a unit impulse (transparent). |
| `predelay` | float | `0.0` | 0…500 (UI and engine) | ms | Wet-only delay, rounded to whole samples. Changing it to a new non-zero length restarts its delay line (a brief gap in the wet); going to 0 and back to the same length replays the old contents of the line (flagged in `extraction/qa/QA-B.md`). |
| `tone` | float | `20000.0` | 1000…20000 (UI and engine) | Hz | Wet-only one-pole low-pass: `y = a·x + (1 − a)·y₋₁`, `a = 1 − e^(−2π·tone/fs)`. Off (bypassed) at 20000. |
| `gain` | float | `1.0` | UI 0…2; engine unclamped | × | Linear wet trim. Never touches the dry. |
| `mix` | float | `1.0` | 0…1 (≤ 0 acts as 0, ≥ 1 as 1) | — | Dry/wet. At ≤ 0 the output is the dry delayed one block, bit-exact, and no convolution runs — the convolution history stands still, so raising `mix` again replays the tail that was in flight when it reached 0, at full level (flagged in `extraction/qa/QA-B.md`). |

## Behaviour
- **Decode.** Resampled to the engine rate if needed. A mono file feeds both
  channels; a WAV with more than two channels keeps the first two (files
  decoded by ffmpeg are downmixed to two). Integer PCM WAVs (8, 16, 24 and
  32-bit) and float WAVs are read directly; anything else needs ffmpeg.
- **Length cap.** 5 s (at fs); a longer IR is truncated, with a 10 ms linear
  fade-out at the cut.
- **Energy normalisation.** Both channels × `1 / max(‖L‖, ‖R‖)`, ‖·‖ =
  √(Σ x²): the louder channel gets unity energy gain (white-ish input comes
  out near its input level) and the stereo image is kept. An IR whose norm
  is ≤ 1e-12 is left as is; a unit impulse is unchanged.
- **Load timing.** A load starts at compile and on any `path` edit, in the
  background (audio never waits for it); the previous IR (or the unit
  impulse) keeps sounding until it is ready, then the new IR is swapped in at
  a block boundary — the old tail stops and the new IR starts from that
  block's input (no crossfade). A failed load keeps whatever was sounding (a
  deviation from the shared media rule, §2.1, which says silent) and is
  retried on every block (flagged). Clearing `path` drops the IR at once and
  cancels any pending load.
- **Wet chain**, per channel: convolution → `tone` → `predelay` → × `gain`.
- **Neutral.** Unit impulse with `mix` 1, `gain` 1, `predelay` 0, `tone` off:
  the input delayed one block, to within ~1e-6 (FFT round-off — not
  bit-exact).
- **Block size.** The latency equals the current block size. A block-size
  change rebuilds the convolution: the tail in flight and the last block of
  dry are lost, and the output restarts from silence. Renders at different
  block sizes agree to FFT round-off (~1e-6), not bit-exact.

## Node UI
A `path` text field with a **Browse…** button opening the shared audio-file
picker (filter: wav, mp3, flac, ogg, m4a, aac, wma, mp4, m4v, mov, mkv, webm,
avi, or all files); a pick stores the absolute path. Drag fields for
`predelay` (ms) and `tone` (Hz); sliders for `gain` (0…2) and `mix`. A failed
load is meant to be named in the status bar ("could not load …"), but the
reference never reports one for this module (flagged).

## Persistence
All parameters above are saved; `path` verbatim. The IR audio is not
embedded — it is re-read from the file on load. Engine state, histories and
filter memory are runtime-only.

## Reconstruction notes
- Reference: uniformly partitioned overlap-save FFT convolution (partition =
  block size, transform = 2 × block size) with a one-block output register.
- `examples/irs/generate_irs.py` writes license-clean synthetic IRs next to
  itself — `room.wav` (0.55 s), `hall.wav` (2.4 s), `plate.wav` (1.4 s),
  44.1 kHz stereo; they are not in git. `examples/convolver_reverb.json`
  names `hall.wav` and stays a transparent insert until it is generated.
- Invariants pinned by tests: streamed output matches direct convolution
  (≤ 1e-4) at several block sizes and IR lengths; an impulse peaks exactly
  one block late at 128 / 256 / 512 / 1024; `mix` 0 = the one-block-delayed
  dry, bit-exact, whatever `gain`; `gain` scales the wet only; a stereo IR
  convolves per channel; a mono IR gives identical outputs; a 1-row voice
  buffer = mono, bit-exact; hot IRs are normalised; long IRs are capped.
