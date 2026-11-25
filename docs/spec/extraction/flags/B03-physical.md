# Flags — B03-physical

Paths are relative to the repo root. "Measured" = reproduced with a scratch script against the
read-only clone (HEAD 486bbe9).

## Apparent bugs
- **sampler — a hit plays at the block-mean pitch, not the pitch at its edge; sounding voices
  pick up pitch one block late.** The hit's rate comes from the block mean
  (`src/pysynthrack/audio/renderers/physical.py:495-496`), is latched at the edge (`:558`), and is
  only refreshed after the block has rendered (`:575-576`). A sequenced pitch step that lands
  mid-block together with its gate therefore plays the first two blocks of the note at a blended
  pitch (measured: octave step at sample 256 of a 512 block → rate √2 for two blocks, then 2.0).
  The comment at `:573-574` says the retrigger "locks the rate at the edge sample" — it does not.
  Every other pitched voice in this batch (pluck, bowed, wind, kick) reads the edge sample.
- **sampler — retriggering a voice during its release clicks.** The old playhead handed to the
  2 ms crossfade tail restarts from full gain (× its velocity) instead of the release level it had
  reached (`physical.py:541-550` hand-off ignores `rel_left`/`rel_total`; tail ramp `:266-288`).
  Measured: constant 0.5 file, 2 s release, retrigger 1.34 s in → output jumps 0.166 → 0.5.
- **sampler (media) — a failed load is never retried while the resolved path string is
  unchanged.** A failure is stored as `loaded_path` (`physical.py:389`), and compile only starts a
  loader when the path differs from it (`src/pysynthrack/audio/numpy_backend.py:1938-1946`). So an
  absolute path whose file appears later stays silent even after a recompile (measured), although
  the status-bar text says "check the file exists" and `src/pysynthrack/ui/app.py:5313-5315` says
  fixing the file and recompiling gets a fresh verdict. Workaround today: edit the path or
  re-create the module.
- **kick_drum — `pitch_cv` is not exponent-clipped.** `tune + 12·cv` goes straight into
  `2.0 ** (tune / 12.0)` (`physical.py:1559,1569`; `numpy_backend.py:728`) without the house
  `_pow2_clipped` door: `pitch_cv` = 1e6 raises OverflowError in the audio thread (measured); a
  NaN gives a NaN hit (measured).
- **kick_drum — a 16-slot `pitch_cv` collapses to the max slot value**, via the velocity helper
  `_drum_edge_value` (`physical.py:1559`; `src/pysynthrack/audio/renderers/_shared.py:619-632`).
  On a keyboard bus never-used slots read 0 V and released slots keep their last note
  (`src/pysynthrack/modules/cv_keyboard.py:26-28`), so the kick plays the highest held pitch, not
  the key just struck (measured: struck −1 V among idle 0 V slots → plays 0 V = C4).
  `docs/MODULES.md:1706-1708` claims the max is "the key just struck" for either jack — true for
  `vel` only.
- **bowed / wind — per-sample mod CVs are not NaN-scrubbed.** One non-finite sample on
  `pressure_cv` / `velocity_cv` (`physical.py:1092-1101`) or `breath_cv` (`:1327-1330`) turns that
  voice's output into NaN permanently; it never early-outs (measured, both modules). The house
  rule elsewhere is "non-finite CV = no modulation".

## Doc / UI disagreements
- **sampler UI — `level` gets the generic unbounded drag field**: the sampler widget block
  (`app.py:4336-4440`) has no `level` branch, so it falls to `app.py:4734-4741`. Engine clamps
  0…1; docs say 0…1. `tests/test_sampler.py:1029-1046` says "no sampler param should fall through
  to a free-range drag" but never checks `level`.
- **drum UI decay ranges differ from the engine clamps** (shared drum widget branch,
  `app.py:3536-3549`): `snare_drum.tone_decay` UI 10…500 vs engine 20…500
  (`physical.py:1594`); `snare_drum.noise_decay` UI 20…1500 vs engine 20…1000 (`:1595`);
  `hat_drum.decay_closed` UI 10…500 vs engine 10…300 (`:1628`); `hat_drum.decay_open` UI 20…1500
  vs engine 50…1500 (`:1641`). Docs give the engine ranges.
- **sampler — in `reverse`, `start_cv` moves the stop point, not the start**: a reversed hit
  always starts at `end − 1` (`physical.py:557`) and runs down to the CV-moved start. MODULES.md
  (`docs/MODULES.md:1191-1206`) presents `start_cv` as re-slicing the hit and does not mention this.
- **sampler — region bounds are not rounded** (`physical.py:447-448`): `start`·N is used as a
  fractional position, so a start that is not an integer sample reads interpolated values, whereas
  `docs/MODULES.md:1127-1128` calls the region "sample-exact".

## Minor quirks (documented in the specs; Matthew to decide)
- **sampler — a non-finite `start_cv` at the edge starts the hit at file position 0**, not at
  `start` (Python `min`/`max` NaN wart, `physical.py:531`); non-finite `vel` → silent hit (`:540`).
- **sampler — while `end` ≤ `start` the renderer returns before touching voices**
  (`physical.py:449-452`): sounding voices freeze and resume when the region reopens, and gate
  edges during the collapse are never seen.
- **modal — at full `spread` the lowest mode is panned hard left**: the pan pattern
  `2·frac(i·φ) − 1` starts at −1 for mode index 0 (`src/pysynthrack/modules/modal.py:122-134`), so
  the fundamental — the note itself — sits entirely in `out_l`. Possibly unintended.
- **`level` clamping is inconsistent across the batch**: sampler, bowed and wind clamp it to 0…1
  in the engine; pluck (`physical.py:771`), modal (`:1735`) and the drums (`:1536`, `:1665`) apply
  it unclamped (UI offers 0…1 everywhere). Likewise bowed/wind `cv_depth`: UI 0…4, engine −10…10.
- **drums — a 16-slot trigger is summed before edge detection** (default collapse,
  `physical.py:1542,1581,1612-1613`), while `vel` takes the max: from a keyboard gate bus, a second
  key pressed while another is held does not fire the drum.
