# Flags — B09-modfx-spectral

Paths are relative to the repo root. "Measured" = reproduced with a scratch script (outside the
clone, bytecode writes off) against the read-only clone at HEAD 486bbe9.

## Apparent bugs
- **convolver — a failed IR load is retried on every block and never reported.** When a load fails,
  the renderer clears `pending` but records nothing (`src/pysynthrack/audio/renderers/spectral.py:241-253`;
  only success sets `loaded_path`, `:252`), so the next block sees `path != loaded_path` again and
  starts another background loader (`:231-239`). Measured: a missing file → 58 loader threads in
  60 blocks; an existing but undecodable file → 25 attempts in 2 s, each a WAV read plus an ffmpeg
  subprocess (ffmpeg installed). And because `loaded_path` stays unset, `media_load_failures`
  skips the module (`src/pysynthrack/audio/renderers/_media.py:135-136`), so the status bar never
  says "could not load" for a convolver (measured: `[]` both times). Contradicts
  `docs/MODULES.md:3625` ("says so in the status bar") and the engine chapter's media rule (§2.1).
  The sampler records the failed path, so it is reported (B03 notes the opposite problem there:
  it is never retried).
- **convolver — a block-size change throws the reverb tail away.** The engines are rebuilt for
  the new block size (`spectral.py:256-270`) and the one-block dry delay is zeroed (`:271`), so the
  tail in flight and one block of dry disappear (measured: tail at 0.77 → 0.0 on a 512 → 256
  switch). The engine chapter (§6.1) requires state to survive a block length that changes; the
  chorus and rotary were reworked for exactly this. It bites on a changed buffer size at Start and
  on any short block, e.g. an offline render's final block.
- **phaser `stages` / vocoder `bands` — the UI dropdown saves a string.** Both dropdowns use
  `_on_param_changed` (`src/pysynthrack/ui/app.py:2372-2377`, `:2403-2408`), which stores the item
  text unchanged (`app.py:4961-4963`, `src/pysynthrack/core/module.py:178-185`), so after an edit
  the patch holds `"stages": "8"` / `"bands": "16"`. The renderers convert (`modfx.py:1008`,
  `spectral.py:62`), so it plays correctly, but the saved type drifts. `freeze.size` and the
  buffered sink's dropdown have converting callbacks (`app.py:4990-5002`, `:4974-4984`). The specs
  tell a port to accept a number or a numeric string.

## Doc / code disagreements
- **convolver — relative paths**: the module docstring says they "resolve against the process
  working directory" (`src/pysynthrack/modules/convolver.py:50-51`); the code tries the patch
  folder, its parent, the working directory, then the install folder
  (`src/pysynthrack/audio/renderers/_media.py:38-56`). `docs/MODULES.md:3625` is right.
- **convolver — "mix = 0 is a bit-exact dry bypass"** (`convolver.py:39-40`, `:57-60`;
  `docs/MODULES.md:3629`): it is the dry **delayed by one block** (`spectral.py:294-297`), as
  `docs/MODULES.md:3654` and `tests/test_convolver.py:206-212` say.
- **convolver — `gain` range**: documented as 0…2 (`convolver.py:56`, `docs/MODULES.md:3628`);
  the engine applies any value, negative included (`spectral.py:299`, `:316-319`). The UI uses the
  generic 0…2 slider (`app.py:4667-4683`).
- **convolver — unpatched `in`**: documented as "silence" (`convolver.py:67`,
  `docs/MODULES.md:3617`); the engine keeps convolving zeros, so a tail in flight rings out first
  (measured). Probably the right behaviour; the docs are imprecise.
- **convolver — stale comment**: the `_IRLoader` docstring says "IRs are not normalised here (a
  later slice)" (`src/pysynthrack/audio/numpy_backend.py:1394-1395`); `_work` normalises
  (`:1436-1437`).
- **freeze — resolution rule**: the module docstring says partials closer than ~4 bins
  (`4·sr/size`, 43 Hz at 4096) are lost (`src/pysynthrack/modules/freeze.py:25-27`); MODULES.md
  says ~3 bins (`3·sr/size`, 32 Hz) (`docs/MODULES.md:3940-3943`). The spec uses ~3 bins, which
  fits the measurements quoted in MODULES.md.
- **vocoder — hiss band**: described as a follower "above the band range"
  (`docs/MODULES.md:4487-4488`, `src/pysynthrack/modules/vocoder.py:21-22`); it is a fixed 5 kHz
  2-pole high-pass (`spectral.py:26`, `:123`), which sits inside the band range at the default
  `freq_hi` of 7500 Hz and does not follow `freq_lo`/`freq_hi`.

## Minor quirks (documented in the specs; Matthew to decide)
- **flanger — the default sweep sits on the delay floor for about a third of every cycle.**
  Standard mode floors the delay at 2 samples (`modfx.py:858-861`); `manual` 1.5 ms ± 2.8 ms
  (`depth` 0.7) goes below it ~33 % of the time. Normal for a positive-delay flanger, but a port
  must reproduce the floor to match the sound.
- **flanger `through_zero` toggle / phaser `stages` change** clear the delay lines or allpass
  memory and restart the LFO at phase 0 (`modfx.py:776-791`, `:1019-1029`): a brief wet gap or jump.
  The measured clock period survives.
- **freeze — hard cuts**: a `size` change drops every hold at once, with no fade
  (`spectral.py:813-831`), and a fifth edge drops the oldest layer abruptly (`:922-923`), which can
  click if that layer is still loud (long `fade`, quick re-triggers).
- **rotary — rotors start at rest** (`modfx.py:383-386`): a freshly created Leslie spins up over
  the first seconds; the drum's 4.5 s time constant means it reaches even the slow speed late.
- **vocoder — the noise seed is `0xB0C0DE + module id`** (`spectral.py:86`): two vocoders hiss
  differently, and a `bands` change restarts the noise sequence.
- **mod-FX CV collapse**: `chorus`/`flanger`/`phaser` `rate_cv` and `manual_cv` use the default
  summing collapse (`_input_buffer`, `src/pysynthrack/audio/renderers/_shared.py:44-52`), so a
  voice CV bus is summed per sample (two rows at +0.5 → +1 octave). It follows the house rule, but
  is meaningless for pitch-like buses (engine chapter §5.4).

## For the engine chapter
- §2.1's media rule ("nothing found → the module stays silent and the failure is reported")
  does not hold for `convolver`: a failed load leaves it transparent (unit impulse, or the
  previous IR), and the failure is not reported (first bug above).
