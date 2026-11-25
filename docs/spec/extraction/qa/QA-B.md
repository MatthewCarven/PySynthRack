# QA-B — independent review of 35 module files

Scope: `lfo adsr ad_envelope function_generator noise sample_hold slew drift chaos
shift_random granular resampler tape pitch_shifter delay reverb chorus flanger phaser
rotary freeze convolver vocoder oscillator fm_op supersaw wavetable_morph organ
distortion waveshaper bitcrusher ring_mod freq_shifter octaver vinyl`.

Method: every file read in full against its module class, renderer, `ui/app.py`
widgets and test names; 12 modules sampled claim by claim (below). Probes ran from
`/home/claude/scratch_qab` against the read-only clone (HEAD 486bbe9). Renderer
paths below are relative to `src/pysynthrack/audio/renderers/` unless given in full.
`check_spec.py` on all 35: **35/35 OK** (before and after editing).

## Files changed

- `lfo.md` — "idle rows run at `rate`" corrected (each row runs at its own CV row's rate); PCG64 note compressed.
- `adsr.md` — unpatched `gate`: only a mono envelope releases, a voice-path one drops to 0 at once; `vel` extra rows ignored; technique note compressed.
- `ad_envelope.md` — unpatched `trig`: same mono/voice distinction; technique note compressed.
- `function_generator.md` — unpatched `trig` row made exact (mono function finishes / `gate` mode falls / voice path resets).
- `noise.md` — filter technique folded into one bullet; "shipped arithmetic" history removed; PCG64 note compressed.
- `sample_hold.md`, `drift.md`, `shift_random.md` — PCG64 note compressed.
- `chaos.md` — RK4 + seeded-start notes folded into one bullet.
- `granular.md` — level normaliser uses the nominal grain length L₀; negative-`seed` crash stated (B06 flag, was missing); technique notes merged; bool options.
- `resampler.md` — "feeds a second buffer" and "cascaded second-order sections" removed; bool options.
- `tape.md` — technique note compressed.
- `pitch_shifter.md` — **latency rule replaced** (old formula wrong, e.g. 9728 vs measured 7680 at 100 ms); latency box; "WSOLA" out of the summary; deep-bass and formant bullets trimmed to behaviour; technique note compressed; bool options.
- `delay.md` — technique note trimmed (ring / whole-plus-fraction read); bool options.
- `reverb.md` — FDN topology moved from Behaviour into one Reconstruction line; "freeze machinery" wording; bool options.
- `chorus.md` — single-precision ulp note removed.
- `flanger.md` — internal line lengths removed; bool options.
- `phaser.md` — `depth` unit "×2 octaves" → "fraction of ±2 octaves".
- `freeze.md` — phase-vocoder + PCG64 notes folded into one bullet; bool options.
- `convolver.md` — **24-bit WAV claim corrected**; `mix` 0 stale-tail and `predelay` stale-replay behaviour added (new bugs); failed load retried every block + §2.1 reference; "off the audio thread" → "in the background".
- `vocoder.md` — seed constant removed (seeded from module id).
- `oscillator.md` — **unknown-`waveform` rule corrected**; 1-row voice buffers are shared (not a mismatch); readout example "(16 voices)" → "(N voices)"; technique note compressed.
- `fm_op.md`, `bitcrusher.md` — bool options.
- `supersaw.md` — phase re-seed only on a row-count change (mono = 1 row); mismatch rule "(neither 1 row)" + §6.8; seed tuple removed.
- `wavetable_morph.md` — **voice-buffer `amp_cv` on a mono stack is not fanned out** (new bug); phase-reset condition; file-loading wording + §2.1; §6.8; technique note compressed.
- `distortion.md`, `waveshaper.md` — a 1-row CV voice buffer is accepted (only other mismatches fail) + §6.8; Polyphony internals simplified; technique notes compressed.
- `vinyl.md` — "absolute" noise window → counted from the module's start (matches its Behaviour and the B10 flag).

Not changed: `slew`, `rotary`, `organ`, `ring_mod`, `freq_shifter`, `octaver`.

Voice-slot wording (task 2): no file in this set still said "16 slots"; the only
16-count leftover was the oscillator readout example. All files that combine voice
inputs state the mismatch rule; four were sharpened (oscillator, supersaw,
wavetable_morph, distortion/waveshaper: 1-row buffers broadcast) and adsr gained the
extra-rows case. No renderer here hard-codes 16 (only a stale comment, `mod_sources.py:593`).

## Accuracy sample (claim → what the code does → fixed?)

**lfo** (`mod_sources.py`)
- rate_cv block mean, exponent ±64, rate 0.001…0.45·fs → `:1484`, `:1492` → OK
- phase wraps mod 1; negative seed → 0 → `:1433`, `:1412` → OK
- unknown waveform → 0.5·depth unipolar → w = 0 then unipolar map, `:1585` → OK
- voice reset: other row count summed, applied to every row → `:1726` → OK
- phase-knob move = reset at sample 0, draws but no re-seed → `:1523`, `:1739` → OK
- UI rate 0.01–120 `%.2f Hz`, cv_depth 0–4, phase `%.2f cyc`, seed 0–999999 → `ui/app.py:4702`, `:4686`, `:1332` → OK
- "idle rows run at `rate`" → each row at rate·2^(d·its own row mean) → **fixed**

**adsr** (`mod_sources.py`)
- attack slope v/attack, from L takes (1 − L/v)·attack → step `:429` × scale → OK
- decay exactly `decay`; release exactly `release` from any level → `:430`, `:512` → OK
- re-struck softer falls at 1/attack → `:523` → OK
- 0 s stage = one sample (probe: attack 0 edge sample = 1.0) → OK
- vel: voice row lending → `:634` → OK (extra rows ignored, added)
- unpatched gate "releases" → voice path switches to mono and clears state: drops to 0 (probe) → **fixed**

**function_generator** (`mod_sources.py`)
- rate_cv summed; rise/fall_cv per row only on equal row count → `:1003`, `:1057` → OK
- R/F = max(1, round(t·fs)), P = max(1, min(round(0.002·fs), ⌊(R+F)/4⌋ or 1)) → `:1114` ff. → OK
- curve k = 1 + 3c / 1/(1 − 3c), sum clamped ±1 → `:944` → OK
- click-free entry cnt = round(R·L^(1/k)) → `:1168`, `:1178` → OK
- loop mono free-runs, voice rows park until triggered → `:1166`, `:1256` ff. → OK
- unknown mode → trigger; UI 0…10 `%.3f s`, curve `%.2f log/exp` → `:1014`, `ui/app.py:4165` → OK
- unpatched trig "rests at 0" → mono finishes the running shape, gate mode falls, voice resets (probe) → **fixed**

**granular** (`pitch_time.py`)
- unpatched `in`: silent, state kept → `:136` → OK
- clamps (buffer, density, size, pitch, spray_pitch, cv depth) → `:147`–`:160` → OK
- L = max(16, round(size·fs/1000)) even; head start and shortening rule → `:241`, `:297` → OK
- level 1/max(1, density·L/fs·m) → uses the nominal L₀, not the shortened L, `:243` → **fixed (wording)**
- NaN position_cv → position 0 → `:291` → OK
- rebuild on buffer / fs / block size → ring size includes the block, `:177` → OK
- 96-grain cap, ±36 st spray clamp → `:28`–`:29` → OK

**pitch_shifter** (`pitch_time.py`, grain engine in `numpy_backend.py`)
- pitch_cv rules (broadcast / per row / 1-row / mean) → `:1105` → OK
- total ±36 st, non-finite → 0 → `:1233` → OK
- grain floor 8 samples, overlap 2…4 → `:1169` ff. → OK
- harmony measured from the input + same CV → `:1298` → OK
- harmony_level 0 discards its engine → `:1207` → OK
- stereo: unequal layouts → voice sides summed first → `:1424` → OK
- latency R ≈ G(1 + 1/r) + G/(2·overlap) → fails at 100 ms (9728 vs measured 7680). Exact rule from `numpy_backend.py:946`, `:948`, `:979`, `:1079`, `:1087`, `:1168`; reproduces all 7 measured cases at 512 (defaults 4608, 20 ms 1536, 100 ms 7680, 100 ms/ov 4 9216, overlap 4 4608, ±12 st 3584/6656) and 18 more at blocks 256/512/1024 (±24 st, 33 ms/ov 3, +7 st/ov 4) → **fixed**

**delay** (`reverb_delay.py`)
- effective delay clamp 2 samples…2000 ms + 2 → `:563` → OK
- tone fc = 200·90^tone → `:490` → OK
- time_cv mean on mismatch / mono `in` → `:349` → OK
- clock: 3-edge span, deadband max(2, span//1024), break rule → `:860` → OK
- locked T halves above 2 s → `:909` → OK
- single echo exactly `time` late (probe: 541 = 100 + 441) → OK
- ping-pong L, R with the far side silent (probe) → OK
- unpatched `in` keeps measuring the clock → `:310` → OK

**freeze** (`spectral.py`)
- unpatched `in` discards state → `:779` → OK
- unknown size → 4096 → `:789` → OK
- ratio 2^clip(pitch/12 + d·cv, ±4) → `:895` → OK
- seed |seed| → `:802` → OK
- latch adopts the sounding hold → `:852` → OK
- ≤ 4 layers, oldest dropped → `:922` → OK
- staged birth 2048 / 4096 → `:493` → OK

**flanger** (`modfx.py`)
- rate_cv per sample clamp(knob·2^(d·cv), 0.01, 20) → `:241` → OK
- manual_cv clamp 0.1…10 ms, ±64 / non-finite rule → `:824` → OK
- standard floor 2 samples; TZ sweep depth·max(D0 − 4, 0); wet 0.5(ref + pol·moving) → `:861`, `:895`, `:927` → OK
- TZ toggle clears lines, clock keys survive → `:779` → OK
- clock: period change keeps phase → `:655` → OK
- UI ranges (rate 0.05–10, manual 0.1–10, feedback ±0.95, depths 0–4) → `ui/app.py:2225`–`:2310` → OK

**convolver** (`spectral.py`, loader in `numpy_backend.py`)
- `mix` ≤ 0 → one-block-delayed dry, no convolution → `:295` → OK (but see new bug 1)
- tone 1000…20000, bypass at 20000 → `:345` → OK
- predelay 0…500, restarts on change → `:357` → OK (but see new bug 2)
- 5 s cap + 10 ms fade; energy normalisation → `numpy_backend.py:1427`, `:1437` → OK
- block-size change rebuilds, tail lost → `:256` → OK
- "24-bit WAV needs ffmpeg" → pinned scipy (≥ 1.11) reads 24-bit directly; probe decodes ±0.5 / full scale exactly (`_media.py:179`) → **fixed**

**oscillator** (`oscillators.py`, `_waveshapes.py`)
- pw clamp 0.05…0.95 and pw_cv law → `:75` ff. → OK
- cents ±100, non-finite → 0; bad note → `freq` → `:137` → OK
- first sample: unpatched at phase 0, patched one increment in (probe −1.0 vs −0.98) → OK
- readout format / precision → `ui/readouts.py:21`–`:65` → OK (example generalised)
- "any other waveform outputs silence" → name split at the last `_`; `sine_wt`, `saw_xyz` play (probe) → `_waveshapes.py:63`, `:95` → **fixed**
- "different row counts fail" → true except 1-row buffers, which broadcast (probe 4+1 OK, 4+2 fails) → **fixed**

**organ** (`oscillators.py`)
- bars int-truncated 0…8, 3 dB/step → `:942` → OK
- constant-RMS over unmasked gains → `:955` → OK
- gate unpatched: silence, state dropped → `:916` → OK
- larger row count, row-0 lending → `:932` → OK
- percussion from silence, lowest row wins → `:1119` → OK
- scanner 412/60 Hz, 0.49/0.98/1.54 ms swings, 40 ms fade → `:835`–`:857` → OK
- drawbar panel vertical 0–8, footage labels, tooltip → `ui/app.py:5575`–`:5602` → OK

**wavetable_morph** (`oscillators.py`)
- position_cv: mono stack reads row 0; voice stack per row, missing rows → row 0 → `:521` → OK
- band once per block per row from the max increment → `:515` → OK
- phase starts at 0, first sample one increment in → OK
- file: mono-averaged, peak-normalised, ≥ 8 samples, ≤ 128 harmonics, failures cached → `:414`–`:441` → OK
- "voice amp_cv fans a mono stack out" → output stays mono, only `amp_cv` row 0 used (probe) → `:547`–`:551` → **fixed** (new bug 3)
- "mono ↔ voice resets the phase" → reset keyed on row count; mono = 1 row (`:498`) → **fixed**

Lighter checks on the other 23 files (box, ports, clamps, voice rules, UI labels):
two more spec errors fixed (ad_envelope unpatched trig; supersaw re-seed condition,
`:259`), plus the distortion/waveshaper 1-row case (probe). Arithmetic re-checked:
reverb/rotary latencies, vocoder Q 3.6, tape/vinyl/rotary cents, delay/reverb corners,
resampler 3898-sample latency, organ swings, FG pulse width.

## New bugs in the Python (not in the batch flags)

1. **convolver — `mix` 0 freezes the convolution, then replays a stale tail.** At
   `mix` ≤ 0 the render returns the delayed dry before `process()` runs
   (`spectral.py:294-297`; process at `:311`), so the partitioned convolver's input
   history stands still. Raising `mix` replays the tail that was in flight, at full
   level. Measured: after 40 silent blocks at `mix` 0, the first block back at `mix` 1
   peaked at 1.73, against 0.045 for a convolver that kept running. Same class as the
   distortion/tape/freq_shifter bypass flags, but not flagged for the convolver.
2. **convolver — stale predelay replay.** The predelay FIFO (`spectral.py:355-361`)
   is kept while `predelay` is 0 and reused when it returns to the same length, so
   up to `predelay` ms of old wet replays. Measured: 1.66 peak on silent input after
   a 40-block spell at 0. The tone filter's memory (`:345-353`) is kept the same way
   while bypassed at 20000 Hz (a small step on re-engage; not measured).
3. **wavetable_morph — voice `amp_cv` on a mono stack keeps only row 0.** The mono
   stack is `(1, F)`; `out * amp_cv` broadcasts to `(V, F)`, then
   `return out32 if voiced else out32[0]` drops every row but 0
   (`oscillators.py:547-551`). Measured: `amp_cv` rows (0, 0, 1, 0) give silence.
   `oscillator` and `supersaw` fan out to a voice buffer in the same patch.

Doc/code disagreements found (minor): `_media.py:171-172` says 24-bit WAVs are
unsupported (they decode with the pinned scipy); the comment at `mod_sources.py:593`
says V is always 16.

## Remaining concerns

- **Voice-path envelopes cut on unpatch.** Unpatching the gate/trigger of a
  voice-path `adsr`, `ad_envelope` or `function_generator` switches it to the mono
  path and clears every row to 0 at once (`mod_sources.py:484`, `:819`, `:1227`),
  which clicks. A mono envelope releases instead. The specs now say so. Matthew may
  want release-on-unpatch in the port.
- `filter.md` (the worked example, outside this set) still says "16-slot"; writers
  copied its phrasing, so it is worth fixing.
- Engine chapter §6.1 says state survives block-length changes. `granular`, `tape`
  and `convolver` (and the pitch-shifter/resampler latencies) do not; their files
  say so, but §6.1 could list the exceptions.
- Engine chapter §3.4's "No depth knob" list still omits `function_generator` and
  `slew` rate CVs (B05 flag).
- The pitch-shifter latency rule describes the reference's grain engine. A port
  with a different time-stretcher will differ; the rule matters only for
  bit-matching.
- `README.md` names `tools/spec_check.py`; the checker used here is
  `/home/claude/work/tools/check_spec.py`.
