# `wavetable_morph` — Wavetable Morph
> Scanning wavetable oscillator: `position` crossfades through a stack of band-limited single-cycle frames (built-in or one imported WAV).

| Property | Value |
|---|---|
| Category | Sources |
| Reference class | `WavetableMorph` — `src/pysynthrack/modules/wavetable_morph.py` |
| Reference renderer | `_render_wavetable_morph` — `src/pysynthrack/audio/renderers/oscillators.py` |
| Polyphony | Voice-aware via `freq_cv`: a voice buffer there gives one independent phase, band and scan position per row. With `freq_cv` mono/unpatched there is one oscillator and the output is always mono — a voice-buffer `amp_cv` is **not** fanned out (unlike `oscillator` and `supersaw`): only its row 0 scales the output (flagged in `extraction/qa/QA-B.md`). A `freq_cv`/`amp_cv` row-count mismatch (neither of them 1 row) makes the render fail (engine-wide silence, §6.8); `position_cv` mismatches follow its row below |
| Channels | Mono |
| Latency | None |
| External resources | Optional single-cycle WAV file (`file`) |

## What it does
A stack of single-cycle waveforms; turning `position` (or patching
`position_cv`) morphs the timbre from one frame to the next. Every frame is
band-limited per octave, so the scan stays alias-free up the keyboard. Three
built-in stacks, or import one cycle of your own.

## Inputs
| Port | Kind | Meaning, range & units | When unpatched |
|---|---|---|---|
| `freq_cv` | cv | Pitch, per sample, 1 octave per unit around `freq`: `f[n] = freq · 2^cv[n]` (no depth knob, not clamped). A voice buffer makes the module voice-aware. | Pitch is exactly `freq`. |
| `position_cv` | cv | Block-rate: `pos_eff = clamp(position + position_cv_depth · mean(cv), 0, 1)` once per block per row. Voice-buffer source: row v reads its own row v; rows it lacks read its row 0; **a mono stack reads row 0 only** (not averaged). Mono source: shared. Non-finite mean → 0. | `pos_eff = position`. |
| `amp_cv` | cv | Linear multiplier, per sample. No depth knob. Voice-aware stack: per row (a 1-row buffer is shared). Mono stack: a voice buffer contributes its row 0 only. | Level is `amp`. |

## Outputs
| Port | Kind | What it carries (range & units) |
|---|---|---|
| `out` | audio | The morphing waveform × `amp` (× `amp_cv`); frames are normalised to peak ≈ ±1. Mono or a voice buffer. |

## Parameters
| Key | Type | Default | Range / options | Unit | What it does |
|---|---|---|---|---|---|
| `freq` | float | `261.6256` | UI 20…4000; engine unclamped | Hz | Base pitch (C4, so it tracks the pitch bus). |
| `position` | float | `0.0` | 0…1 (engine clamps) | — | Scan point: `x = pos_eff · (N − 1)` over N frames; output = linear crossfade of frames ⌊x⌋ and ⌊x⌋+1 by the fraction. Inert with a 1-frame (file) stack. |
| `position_cv_depth` | float | `1.0` | UI 0…4 | position per CV unit | Scales `position_cv`. |
| `table` | enum | `"analog"` | `"analog"`, `"vowel"`, `"metallic"` | — | Built-in stack (below). Any other value plays `"analog"`. Ignored while a `file` loads successfully. |
| `file` | path | `""` | WAV path, or `""` | — | Single-cycle WAV to use instead of `table`. Empty, missing or unreadable → the `table` stack, silently. |
| `amp` | float | `0.5` | UI 0…1; engine unclamped | linear | Output level. |

| Stack | Frames (N) | Frame contents (harmonic k amplitudes; up to 128 harmonics) |
|---|---|---|
| analog | 4 | sine (k=1) → triangle (odd k, ±1/k², sine phase) → saw (1/k: a falling ramp) → square (odd k, 1/k). Position 0, 1/3, 2/3, 1 land each shape exactly. |
| vowel | 5 | A, E, I, O, U: two Gaussian bumps centred at harmonic numbers (6, 11), (4, 18), (2.5, 21), (4, 7), (2.5, 5), widths 1.8 and 2.5 harmonics, second bump × 0.6, all × k^−0.3. Bumps are at fixed harmonic numbers, so the "formants" move with pitch (generic vowel colour near 130 Hz). |
| metallic | 4 | Sparse sets {1, 6, 13}, {1, 5, 11, 19}, {1, 7, 15, 26, 38}, {1, 9, 17, 29, 44, 61}, amplitude 1/√k, fixed pseudo-random phases. |
| file | 1 | The WAV's first-cycle spectrum: whole file treated as one cycle; stereo averaged to mono; peak-normalised; DC removed; harmonics 1…min(128, ⌊length/2⌋) kept with their phases. Needs ≥ 8 samples. |

## Behaviour
- **Band-limiting:** each frame exists in octave bands (as the oscillator's
  `_wt` shapes); the band is chosen **once per block per row** from that row's
  highest frequency in the block, so a block straddling a note change plays on
  the higher note's band. Each frame is normalised by one scalar (its fullest
  band's peak), so crossfades and band changes do not pump.
- **Phase:** starts at 0 (the first sample is one increment in), free-runs
  across blocks and Stop/Start, never reset by notes; a change of row count
  restarts every phase at 0 (mono counts as one row, so mono ↔ a 1-row voice
  buffer keeps the phase).
- A position sweep is click-free (block-rate steps in crossfade weight only).
- **File loading:** the path is read as written (relative paths from the
  working directory, not the patch folder; an exception to the media-path
  rule, §2.1), synchronously on first use while rendering; the result —
  including a failure — is kept per path for the engine's lifetime, so a file
  fixed after a failed load is not retried until the path text changes or the
  app restarts.
- Non-finite `freq_cv`: NaN makes the render fail (engine-wide silence until
  the next compile); inf poisons the row's phase permanently (both flagged).
- Block-size independent for a constant pitch; not bit-exact over long
  renders (ulp drift) or when a note change moves the band choice.

## Node UI
`table` dropdown; sliders for `position` and `amp`; drags for `freq`
(`%.1f Hz`) and `position_cv_depth` (`pos/unit`); a `file` text field with a
**Browse...** button (the shared WAV picker; choosing a file writes its path
into `file` and shows `Selected: <name>` in the status bar).

## Persistence
All parameters are saved, `file` as the path text. Loaded tables, phases and
the per-path load cache are runtime-only.

## Reconstruction notes
- Reference = additive frames in 11 octave bands from 20 Hz (each band keeps
  the harmonics below Nyquist at its top edge), linearly interpolated and
  crossfaded in the time domain.
- Pinned: position 0 = pure sine, 1 = square, the thirds = triangle and saw;
  crossfade linear at a probe harmonic; position sweep click-free; high notes
  keep aliasing > 40 dB down; vowel and metallic differ; a single-cycle WAV
  round-trips; a bad file falls back to the table; `position_cv` adds with
  depth; rows independent; constant pitch matches across block sizes.
