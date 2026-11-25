# QA-A — independent review of batches B01–B04 (34 module files)

Reviewer: independent QA pass, HEAD 486bbe9. Code wins over docs. Probes were run
from `/home/claude/scratch_qaa/` against the read-only clone (`python3 -I`).
`check_spec.py` on all 34 types after editing: **34/34 OK**.

## Files changed (one line each)

- `speaker_output.md`: "16-slot" → any slot count (engine §5.4); master-bus scrub/clip paragraph cut to a pointer (engine §6.2, §6.6); invariant wording.
- `left_speaker_output.md`: voice-slot wording (Polyphony, invariants); scrub/clip pointer to engine §6.2.
- `right_speaker_output.md`: voice-slot wording; scrub/clip pointer to engine §6.2.
- `stereo_speaker_output.md`: voice-slot wording, plus "each input collapses on its own"; **NaN-CV bullet corrected** (only NaN gives a non-finite sample, ±inf pins the rail); pointer to engine §6.2.
- `specific_stereo_speaker_output.md`: voice-slot wording; **the ring starts empty unless a buffered-family sink shares the stream (then it is primed half full)**, in Latency and Behaviour; **an unknown or ambiguous device name fails at once and is retried at the next stream change** (the text said "not retried"); pointer to engine §6.6.
- `buffered_specific_speaker_output.md`: voice-slot wording; **governor-state reset stated exactly** (dropped when routed and ungoverned, and at Stop; a trip to the master bus keeps it); technique note cut to one line, with no algorithm acronym.
- `disk_writer.md`: voice-slot wording (the sides collapse independently); **Latency corrected**: the file starts with the block that opened the take; "never runs on the audio path" changed to the observable "never stalls the audio"; pointer to engine §2.
- `clock.md`: the edge-detection bullet points to engine §3.2; technique note cut to one line (the double-precision mean is covered by engine §3.5).
- `sequencer.md`: **`seed` coercion corrected** (a fractional value truncates; only non-numeric → 1); the `clock` port points to engine §3.2; "original engine" history replaced by a behavioural invariant.
- `possibility_seq.md`: `seed` coercion corrected; the `clock` port points to engine §3.2.
- `possibility_selector.md`: `seed` coercion corrected.
- `arpeggiator.md`: `seed` coercion corrected.
- `chord.md`: "pre-inversion engine" history replaced by the behavioural invariant.
- `cv_recorder.md`: `feedback` unit; **`rec` unpatched quirk** (pulling a high cable does not end the take); **`play` unpatched quirk in `one_shot`** (pulling a low cable fires one lap); fractional clocked-`length` quirk added; Persistence qualified by the engine §6.4 load inheritance.
- `sampler.md`: **Polyphony rewritten for any slot count** (the largest input sets the count, a shorter input lends its first slot, engine §5.4); `out` "Mono or 16 slots" → one slot per playhead; **non-finite `vel` / `start_cv` corrected** (+inf `vel` is unguarded; +inf `start_cv` drops the hit); relative-path paragraph → pointer to engine §2; technique note cut to one line; `level` unit; invariant wording.
- `pluck.md`: **Polyphony rewritten** (the slot-count rule; `vel` never sets the count and reuses its first slot); "16-string instrument" generalised; **silent-hit bullet corrected** (NaN is silent, +inf is unguarded); technique note condensed to one bullet; `level` unit; invariant wording.
- `modal.md`: Polyphony rewritten for any slot count; `level` unit; invariant wording.
- `bowed.md`: Polyphony rewritten; **NaN bullet corrected** (only NaN poisons, and because the CV is shared it hits every sounding string; ±inf pins); technique note condensed; `level` unit; invariant wording; **block-length-change quirk added**.
- `wind.md`: as `bowed.md`, plus the `seed` coercion detail.
- `kick_drum.md`: "16-slot" → voice-buffer (Polyphony and bullet); the overflow now states its consequence (engine silenced until the next compile, engine §6.8) and that a port should clip; `level` unit.
- `snare_drum.md`: voice-slot wording (Polyphony and bullet); `level` unit.
- `hat_drum.md`: voice-slot wording (Polyphony and bullet); `level` unit.
- `keyboard.md`: the note map points to app-shell §3.2 (`A` … `;`); allocation points to engine §5.2; **dead-`;` reference quirk** added; `int()` → floor; `amp` unit.
- `cv_keyboard.md`: the `octave` row points to the app-shell §3.2 17-key map; dead-`;` quirk added.
- `cv_gates.md`: the `e5` row marks the `;` key as dead in the reference; the mapping bullet points to app-shell §3.2; dead-key quirk added; an implementation-only invariant ("distinct buffers") dropped.
- `key_trigger.md`: **`key` options rewritten to the names actually saved** (app-shell §3.4), with `;` as intended; routing points to app-shell §3.3; Reconstruction lists the quirks (`;` unbindable; `Space`/`Semicolon`/`Apostrophe`/`Equal`/`Backtick` never produced; accept every spelling on load); toolkit API names removed.
- `key_cv.md`: Polyphony and `in` wording for any slot count; the `key` row points to app-shell §3.4 and routing to app-shell §3.3; key-name quirk line; invariant wording.
- `midi_input.md`: allocation points to engine §5.2; `amp` unit (16 slots kept: the module fixes 16).
- `file_player.md`: path resolution → pointer to engine §2; `gain` unit.
- `mic_input.md`: `gain` unit.
- `meter.md`: "original formula" history replaced.
- `scope.md`: technique note no longer mentions threads or rings; **new bullet**: with only `in_r` patched, `dual` draws it alone and `mono`/`xy` draw nothing.
- Unchanged: `fader_seq.md`, `warping_buffered_speaker_output.md`.

Units: linear gain/level/amp cells harmonised to `× (linear)` (were `gain`, `linear` or `× (linear)`).

## Accuracy sample (claim → what the code does → fixed?)

Checked 19 modules against the module classes, the renderers, `ui/app.py`, `ui/buffer.py`, `ui/scope_math.py` and the tests; the starred ones were probed.

**buffered_specific_speaker_output**
- `buffer_size` clamps 16…8192, junk → global block → `_sink_block_size` does exactly that → OK.
- `device_block` auto/empty/junk follows `buffer_size`; numbers clamp 16…8192 → `_sink_device_block` → OK.
- `buffers` 2…32, junk → 8 → `_sink_buffers` → OK.
- Ring = max(buffers × buffer_size, 2 × device_block when apart), ≥ 8192 on the host-chosen rung → `_DeviceOutput.__init__` / `open()` → OK.
- Opens half full → `_prime_half` for keys used by a buffered sink → OK.
- Target `1 + depth·mean`, auto `1 + 0.5(0.5 − fill)`, clamp 0.5…2, `r ← r + 0.2(t − r)` from 1.0 → `_governed_ratio` → OK.
- Push = max(1, round(frames·ratio)), clipped ±1 → `render_block_multi` → OK.
- "Otherwise governor state is discarded" → dropped only on the routed-ungoverned branch and at Stop → **fixed**.
- Readout states, colours, 1.5 s amber, swing line → `_update_sink_buffers`, `format_sink_buffer` → OK.

**specific_stereo_speaker_output**
- Sinks on the same device at the global block share one stream → `_stream_key` → OK.
- `"<tag>: <name>"` labels, WDM-KS hidden, bare-name preference order → `output.py` → OK.
- Ladder: halve down to 256, then host block; ring ≥ 8192 on the last rung → `_open_ladder`, `open()` → OK.
- "The ring starts empty" → primed half full when a buffered sink shares the key (`prime=key in buffered_keys`) → **fixed**.
- "Unknown name not retried" → `ValueError` skips the ladder, but the key is retried at the next `_sync_device_outputs` → **fixed**.
- Refresh and fallback status strings → `_on_refresh_devices`, `_report_sink_streams` → OK.

**stereo_speaker_output**
- `width` clamped before and after CV; `pan` clamped after CV → `_drain_stereo_speaker` → OK.
- Mode set by whether a cable lands on `in_r` → OK.
- `cv_depth` 0 disables both CVs → OK.
- UI ranges and the `per unit` drag → `app.py:2476-2503` → OK.
- *"A NaN/inf CV yields a non-finite sample" → `np.clip` pins ±inf, only NaN propagates (probed) → **fixed**.

**disk_writer**
- `trunc(clamp·32767)` → the int16 cast truncates → OK.
- Take opens on the first armed block that has a signal; armed but unpatched writes no file → OK.
- New take on a `path`, `timestamp` or channel-count change → OK.
- 64-block queue, drops counted per take → OK.
- Timestamp names and `_2` stepping → `recordings.py` → OK.
- "File starts with the first block after the take opens" → it starts with the opening block itself → **fixed**.

**clock**
- `bpm` and `division` floored at 1e-6; `pulse_width` clamped 0.001…0.999 → OK.
- `swing` non-numeric or NaN → 0 → OK.
- `bpm_cv` exponent clipped ±6, non-finite → 0 → OK.
- `reset` / `run` summed; CVs are the full mean → OK.
- UI labels and ranges → `app.py:1347-1406` → OK.

**sequencer**
- `steps` clamped 1…16 → OK.
- An unknown direction acts as forward → OK.
- "`seed` non-integer → 1" → `int()` truncates floats; only non-numeric → 1 → **fixed** (also in `possibility_seq`, `possibility_selector`, `arpeggiator`).
- Reset is applied before the clock on the same sample; gate 0 until the next edge → OK.
- `random`: no draw at N = 1, `reverse` ignored → `next_step_index` → OK.
- Shrink rule (idx ≥ N → N − 1) and reversed starts → OK.
- Pitch latched at the edge; `stepN_on` read live → OK.

**possibility_selector**
- `parse_route`: digits 1–4, `?` alone is all four, junk is a rest → OK.
- Weighted pick `u·total` with strict `<`; all-zero weights → fair draw → OK.
- Balanced deal when the weights are equal, floor(u·count) → OK.
- Click cycle (rest or junk → `1`, open subset → `0`) → `next_state` → OK.
- `in` unpatched routes the clock; nothing patched → zeros → OK.
- Same-sample order reset → reroll → step; a seed change resets the edge memory → OK.
- Test pins (routes 1,2,3,4 and 1,4,1,2) → `test_possibility_selector.py:394-420` → OK.

**possibility_seq**
- `steps` junk → 16; mode fallback; a junk state plays as `0` → OK.
- Bag deals only at p == 0.5 → `resolve_step` → OK.
- Loop wrap clears the take except from before step 1; reset keeps the take → OK.

**chord**
- Preset table and spread offsets (0, +12, −12, 0) → `chord.py:83-100` → OK.
- Inversion: ties go to the lower slot → OK.
- Strum = round(ms·fs/1000) → OK.
- `changed` pulse length and masking → OK.
- Live enable under a held gate (strum 0 vs > 0) → OK.

**arpeggiator**
- Pitch rows fewer than gate rows → row 0 is reused → OK.
- Internal clock: round period, first half high, reset forces a step → OK.
- Same-sample order falls → rises → reset → clock → OK.
- `hold` press-from-silence rewinds → OK.

**cv_recorder**
- L = round(length·fs), or round(length × period) after the clock's second tick → OK.
- Sync every max(1, round(length)) ticks → OK.
- `speed_cv` quantised: floor(base·2^e + 0.5) clamped 1…8, e clipped ±4 → OK.
- Event order clear, rec, tick, reverse, play → OK.
- One-shot lap of 2L half-slots that holds the last slot → OK.
- Knob ramp formula → OK.
- *"`rec` unpatched: nothing recorded" → pulling a high cable keeps recording (probed) → **fixed** (quirk).
- *"`play` unpatched, one_shot: no lap" → pulling a low cable fires one lap (probed) → **fixed** (quirk).

**sampler**
- Parameter clamps (`root` 0…127, `tune` ±12, `fine` ±50, `level` 0…1, …) → `_f` → OK.
- Rate law, ±64 exponent clip, non-finite → 0 → `playback_rate` → OK.
- Retrigger: 2 ms tail, ramp-in max(attack, 2 ms) → OK.
- 120 s cap with a 10 ms fade → `_SampleLoader._cap` → OK.
- UI ranges (root combo C0…C8, …) → `app.py:4336-4440` → OK.
- "16 slots → 16 playheads" → V = largest row count, shorter inputs reuse row 0 → **fixed** (wording).
- *"Non-finite `vel` = silent hit" → NaN/−inf silent, +inf gives an inf output (probed) → **fixed**.
- *"Non-finite `start_cv` starts at the beginning" → NaN/−inf yes; +inf drops the hit (probed) → **fixed**.

**pluck**
- f0 clamped 20 Hz…sr/4 → OK.
- Both inputs unpatched → state dropped, silence → OK.
- `vel` read at the edge; a ≤ 0 hit is silent with no relock or clear → OK.
- Silence threshold 1e-5 → OK.
- `level` unclamped; UI drag and sliders → OK.
- "16 slots → 16 strings" → V comes from `pitch`/`trigger` only, and `vel` reuses row 0 → **fixed** (wording).
- *"Non-finite `vel` = silent" → +inf poisons the string (probed) → **fixed**.

**midi_input**
- Channel filter (0 omni, 1…16, anything else accepts nothing) → OK.
- `octave_shift` drops notes outside 0…127 → OK.
- Velocity curve clamped and keyed on the pre-shift note → OK.
- CC 64 threshold 64; CC 123 clears voices only → OK.
- Bend /8192 clamped ±1; `pitch_cv` is the same value in all 16 rows → OK.
- `velocity_cv` ignores `velocity_sensitive` → OK.
- `stop_midi` resets the pedal, wheels, aftertouch and learn; an auto device reopens at every compile → OK.
- Dialog buttons and strings → `app.py:6103-6290` → OK.

**file_player**
- Disarm parks at 0 and drops seeks; pause holds the playhead and still applies seeks → OK.
- 0.5 s prebuffer applies only at pos 0 → OK.
- A loop wraps only once the total length is known → OK.
- Stop rewinds every player → OK.
- Seek = clamped fraction × known length → OK.
- Queue advances on the decode generation; kick-start only while running → `_advance_file_playlists` → OK.

**scope**
- Window round(time_div·10·sr/1000) ≥ 2; search slack max(window, 1 s) → OK.
- `gain` ≤ 0 → 1 → OK.
- Glow alpha formula, `glow_frames` clamped 2…16 → OK.
- 200 columns; 220×110 face with a cross-hair → OK.
- *Only `in_r` patched: undocumented → `dual` draws it alone, `mono`/`xy` draw nothing (probed) → **added**.

**meter**
- `release` clamped 0.02…4 (UI 0.02…2) → OK.
- Peak, rms and LUFS formulas and K-weighting constants → OK.
- Hold 1.5 s; lamp 2.0 s; clip events → OK.
- `-inf` at or below −90; linked readouts → OK.

**bowed / wind**
- *"A non-finite CV sample poisons the voice" → only NaN does, and every sounding voice; ±inf pins (probed) → **fixed**.
- *State is kept across block-length changes → it is re-initialised (probed) → **quirk added**.

**kick_drum**
- The `pitch_cv` overflow claim is true; its consequence (engine §6.8 silence) is now stated → clarified.

**Keyboard family**
- The `;` key, the key names and the 17-key map aligned with app-shell §3.2–§3.4 (task 3).

Totals: 13 factual errors corrected (counting the `seed` coercion once across its five files) and 4 omissions added (cv_recorder fractional length, the bowed/wind block-length reset, scope with only `in_r`, the kick overflow consequence). The voice-slot fixes (task 2) and the keyboard alignment (task 3) come on top. Everything else was wording, pointers and units.

## New bugs in the Python itself (not spec errors; not in the writers' flags)

1. **bowed / wind: a block-length change resets every voice.** The state is rebuilt when `frames` differs from the last call (`src/pysynthrack/audio/renderers/physical.py:1064` for bowed, `:1297` for wind). In a probe, a held note rendered at 512 then 256 dropped from 0.38 peak to 0.0005 (bowed) and 0.0 (wind), then re-attacked. This violates engine §6.1 (a length change must keep state). It is latent, because the engine renders a fixed block size.
2. **`vel` = +inf is not guarded.** `max(0, vel)` passes +inf: sampler `physical.py:540`, pluck `:873`, kick `:1558`, snare `:1600`, hat `:1632`, `:1645`. The probe gave non-finite output in all five. The pluck string then stays non-finite until its state is dropped, because NaN never passes the silence test. The bus scrub hides this from the speakers, but it breaks engine §8 invariant 5 for anything downstream.
3. **cv_recorder: pulling a high `rec` cable leaves it recording.** Rec edges are computed only while the jack is patched (`sequencing.py:1603-1608`), so `recording` stays on: `replace` keeps overwriting the loop with live input, and `overdub` keeps piling layers. Probed.
4. **cv_recorder: in `one_shot`, pulling a `play` cable that is low fires one lap.** The unpatched-means-playing path injects a `play_on` event (`sequencing.py:1628-1629`), and one_shot treats that as a trigger (`:1760-1766`). Probed.
5. **scope: with only `in_r` patched, `mono` and `xy` draw nothing.** xy builds a one-point stand-in for x (`ui/scope_math.py:208`), and the face needs at least 2 points (`ui/app.py:7835`). Minor, and arguably a design gap.

## Remaining concerns

- **Key names.** DearPyGui is not installed in this sandbox. The `Colon`/`Spacebar`/`Quote`/`Plus`/`Tilde` facts come from app-shell §3 and `_flags/C0b-app-shell.md` (the task says they were confirmed on 2.3.1). App-shell §3.4 gives no intended saved name for `;`. I described `;` as intended-bindable without inventing a name; the toolkit's would be `Colon`. Matthew or the app-shell owner should decide the canonical spelling.
- **Technique notes.** The pluck, bowed and wind notes are each one bullet now, but they keep the few constants that set the sound (pluck loop gain and exciter coefficient, bowed table slope and bow speed, wind mouth pressure). A stricter what-not-how reading would drop them and point at the renderer.
- **Units.** I harmonised linear gain to `× (linear)` inside these 34 files only. Other batches may still use `gain` or `linear`.
- **Out of scope.** The worked example `filter.md` still says "16-slot input gets 16 independent filters".
- **Load inheritance.** The engine-wide state inheritance on patch load (engine §6.4) also affects files that say "runtime-only" (cv_recorder loops, meter averages, scope captures, key latches). Only `cv_recorder.md` now mentions it; the engine chapter carries the general caveat.
- **Unchecked claims.** Measured figures in the B03 files (peak levels, tuning tolerances, spectral numbers) were not re-measured. They are consistent with the tests that pin them.
