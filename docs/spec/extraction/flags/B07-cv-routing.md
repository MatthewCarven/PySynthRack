# Flags — B07-cv-routing

Paths are relative to the repo root. "Measured" means reproduced with a
scratch script run outside the clone (bytecode writes off, crash reports sent
to a temporary HOME) against the read-only clone at HEAD 486bbe9.

## Apparent bugs
- **vca: mismatched voice row counts silence the whole engine (confirms the
  engine chapter's finding).** `_render_vca` multiplies the two buffers
  directly (`src/pysynthrack/audio/renderers/cv_routing.py:123-134`).
  - *Failure:* with 16-row `keyboard` audio in `audio` and a `chord`-gated
    `adsr` (4 rows) in `cv`, it raised `ValueError: operands could not be
    broadcast together with shapes (16,512) (4,512)` on block 1, with no
    note held. 4 × 16 and 3 × 2 fail the same way; 16 × 1, 1 × 16, mono ×
    voice and equal counts work.
  - *Engine:* `_fill_output` catches the error, sets the crash latch and
    zero-fills (`src/pysynthrack/audio/numpy_backend.py:2534-2551`, latch
    set at `:2604`). Measured: every output went silent, including an
    unrelated oscillator → speaker in the same patch.
  - *No recovery:* a recompile clears the latch (`numpy_backend.py:1849`),
    but the next block fails again, so the patch stays silent until one of
    the two cables changes.
  - *Offline:* the render loop calls `render_block` unguarded
    (`src/pysynthrack/cli.py:188`). Measured: an unhandled ValueError and no
    WAV written.
  - *Port:* needs one engine-wide mismatch rule (see the cv_math item below
    and engine chapter §5.4).
- **matrix_mixer: the same failure.** Rows feeding one column are summed and
  then multiplied by that column's CV with no row-count reconciliation
  (`cv_routing.py:64-86`). Measured: a 16-row `in_1` plus a 4-row `in_2`
  into `out_1` (`g21` ≠ 0) raises, and so does a 16-row `in_1` with a 4-row
  `cv_1`. The same two inputs on the identity diagonal (separate columns)
  render fine.
- **mixer: voice-buffer gain CVs are summed, so they are not per-voice
  VCAs.** Both `in{i}` and `gain{i}_cv` go through the default summing
  collapse (`cv_routing.py:574-581`), giving
  `gain · (Σ audio rows) · (Σ CV rows)`. Measured: two voices at 0.25 with
  per-voice envelopes at 1 gave 1.0, where a per-voice VCA gives 0.5. The
  CV is advertised as "VCA-style" (`docs/MODULES.md:5452`,
  `src/pysynthrack/modules/mixer.py:46-50`) without that caveat. Either
  document it or multiply per row before the collapse.
- **autopan (also phaser and flanger): a `division` edit is ignored under a
  steady clock.** `_mod_clock_sync` recomputes `period = interval ·
  division` only at an edge whose measured interval differs from the
  previous one (`src/pysynthrack/audio/renderers/modfx.py:641-656`). Under
  a steady clock that never happens, so a new `division` waits until the
  tempo changes or the clock is re-patched. Measured: `division` 1 → 4
  mid-run; the period stayed at 11025 samples for 200 more blocks. The
  same routine drives `flanger` (`modfx.py:845`) and `phaser`
  (`modfx.py:1065`), which B09 owns.
- **audio_to_cv: one non-finite input sample poisons the follower for
  good.** The block solve declines on non-finite input
  (`src/pysynthrack/audio/renderers/_shared.py:201-206`); the per-sample
  fallback then carries NaN into the level (`_shared.py:268-272`), and the
  stored level is never scrubbed (`cv_routing.py:223`, `:258`). Measured:
  one NaN gives NaN for the rest of that block and every later block; +inf
  becomes NaN one sample later. Only a layout change (mono ↔ voice, row
  count) resets it. This conflicts with house invariant 5; suggest
  scrubbing the input or the level in the port.
- **quantizer: the custom tickboxes are intervals above `root`, but they are
  labelled as absolute notes.** The renderer rotates the ticked set by the
  root (`src/pysynthrack/audio/renderers/sequencing.py:848-858`). The panel
  labels the boxes C, C#, … B (`src/pysynthrack/ui/app.py:3033-3046`), and
  the docs call them pitch-class tickboxes (`docs/MODULES.md:5997`,
  `src/pysynthrack/modules/quantizer.py:53`, `:94`). Measured: ticking C
  and G with root D emits D and A. Either relabel the boxes relative to
  the root or stop rotating custom sets. The spec describes the code.
- **cv_to_frequency: a non-finite CV poisons the phase for good.** The CV →
  Hz map lets NaN through (`cv_routing.py:445`; the clip passes NaN) into
  the oscillator's shared phase integrator
  (`src/pysynthrack/audio/renderers/oscillators.py:1378-1446`). Measured:
  one NaN sample gives NaN output from then on. This is the
  oscillator-family behaviour B10 flags; listed here because this module
  has its own path into it.

## Behaviour Matthew should decide on
- **A fourth row-mismatch rule.** `cv_math` cuts two voice operands with
  different row counts to the **smaller** count and drops the extra rows
  (`cv_routing.py:688-692`; pinned by `tests/test_cv_math.py:159`). The
  engine chapter (§5.4) lists three other rules: larger count plus row 0,
  sum-and-share, and fail (`vca`, `matrix_mixer`). The port should pick one.
- **State on unpatch is inconsistent.** `schmitt` and `audio_to_cv` keep
  their state while the input is unpatched (`cv_routing.py:326-329`,
  `:165-169`). Re-patching therefore resumes it: a schmitt that was high
  stays high for a CV inside the band. `quantizer` and `mid_side` drop
  their state (`sequencing.py:835-838`, `cv_routing.py:989-998`). Each
  module file states its own behaviour.
- **Merged `changed` pulses.** A quantizer note change during a running
  pulse restarts it (`sequencing.py:951-960`). Changes closer than 220
  samples (5 ms) therefore give one long pulse with a single rising edge,
  and a downstream envelope fires once for two notes.

## UI issues
- **matrix_mixer grid cells are not registered as parameter widgets.**
  `_build_matrix_grid` never adds its drags to `_param_widgets`
  (`src/pysynthrack/ui/app.py:5626-5635`, compare `:850-854`). The bare
  mouse-wheel nudge (`app.py:6749-6772`) therefore skips them, and Ctrl+wheel
  over a cell zooms the canvas instead of fine-adjusting it
  (`app.py:6740-6747`).
- **quantizer tickboxes and the wheel nudge (suspected, not verified;
  Dear PyGui is not installed in the sandbox).** The whole twelve-box bank
  is drawn inside the `custom_c` call (`app.py:3030-3047`), and node
  creation then registers `dpg.last_item()` under `custom_c`
  (`app.py:850-854`). If that is the last box drawn ("B"), wheel-nudging
  "B" writes `custom_c`. The other eleven boxes are never registered.

## Doc/code disagreements (code followed)
- Loop latency is quoted as "~10.7 ms at 48 kHz / 512"
  (`docs/MODULES.md:5489`, `src/pysynthrack/modules/matrix_mixer.py:15`).
  The engine is fixed at 44.1 kHz, so one 512 block is ~11.6 ms.
- `audio_to_cv.gain` range "≥0" (`docs/MODULES.md:5415`): the engine accepts
  a negative gain, which inverts the CV (UI 0…2).
- `autopan.cv_depth` "0 … 4" (`docs/MODULES.md:5620`): that is the UI range.
  The engine clamps to ±16 (`cv_routing.py:837`), so a hand-edited negative
  depth inverts `rate_cv`.
- `quantizer.transpose` "−24 … +24" (`docs/MODULES.md:6033`): UI only. The
  engine adds any value (measured: 30.5 st gives 30.5).
- Still "_To document._" stubs: `vca` (`docs/MODULES.md:2289`),
  `cv_to_frequency` (`:958`), `cv_to_audio` (`:5427`), `schmitt` (`:5433`),
  `combiner` (`:5467`), `cv_combiner` (`:5472`).

## Porter notes
- In `autopan`, `pan_cv` averages a voice buffer per sample
  (`cv_routing.py:902-905`), while `rate_cv` and `clock` go through the
  summing collapse (`cv_routing.py:850`, `modfx.py:614`). The docs give only
  the `pan_cv` rule.
- These parameters are read with a bare float conversion, so a hand-edited
  non-numeric value raises in the audio thread (the engine-wide C0a item):
  `vca.gain`, the `mixer` gains, `constant.value`, `cv_scale.scale`,
  `cv_offset.offset`, `cv_to_audio.gain`, the `audio_to_cv` parameters, the
  `schmitt` thresholds and the `cv_to_frequency` frequencies. `matrix_mixer`,
  `mid_side`, `autopan` and `quantizer` fall back to defaults instead.
- `mid_side` at `width` 1 is described as "bit-close" in its docstring. It is
  bit-exact at ordinary levels (measured on 65 536 random samples); only a
  channel ~10⁹ times smaller than the other loses bits.
- The `changed` pulse length is `round(0.005 · fs)`, rounded half to even:
  220 samples at 44.1 kHz.
