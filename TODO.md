# PySynthRack — Roadmap

Living list of what's next. Edit freely.

> Compacted 2026-07-03: the completed history — all of v0.1–v0.4 plus every
> shipped Later/wishlist and CV-coverage entry — moved **verbatim** to
> [TODO-ARCHIVE.md](TODO-ARCHIVE.md). Archived entries keep their follow-up
> notes; grep the archive before assuming an idea is new.
>
> Consolidated 2026-10-10, the second pass: everything done, closed,
> superseded or duplicated moved **verbatim** to TODO-ARCHIVE.md §
> "Consolidation of 2026-10-10", under the section heading it had here,
> and what is still open is regrouped into the sections below. Matthew's
> 2026-10-05 listening verdicts are recorded there as EARS PASSED. The
> `Later:` / `Follow-ons:` ideas on shipped entries went with those
> entries, so grep the archive (and docs/MODULE_IDEAS.md) before assuming
> an idea is new; the few open threads lifted out of archived entries say
> "Hoisted 2026-10-10".

## Listening session checklist (banked, 2026-09-19)

Everything that shipped since the last quiet room, in the order that
makes sense to sit through. Load the file, press Start, and the note in
brackets says what to listen or look for. Tick as you go; anything that
sounds wrong, one line here is enough and Claude takes it from there.
(Older banked items are under "Still owed from earlier sessions" at the end.)

**First run `python examples/samples/generate_samples.py` once** (the
sampler examples need it).

**2026-10-05:** Matthew heard twelve of the older banked files; his
verdicts are in TODO-ARCHIVE.md (§ Consolidation of 2026-10-10, under
"The sampler"), and what is left of that bank is under "Still owed from
earlier sessions" below.

*The delay's clock sync + stereo echo (landed 2026-11-11) — newest, start here.*
Every existing example that uses the delay renders bit-identical (checked at
block 512 and block 100), so the only thing to hear is new.
- [ ] `delay_pingpong_sync.json` — the 120 BPM clock drives both the sequencer and the delay's `clock` (`division` 1, `feel` dotted), with `out_l`/`out_r` into the stereo output. The echoes should bounce left and right and stay locked to the beat.
- [ ] **Call 3, crossfade vs bend.** In that patch, change the clock's `bpm` while it plays. The echo time follows with a 10 ms crossfade, so there should be no pitch swoop and no click. Is that enough, or do you want a tape-style `bend` option as well?
- [ ] **EYES on the panel:** the delay node shows `division`, a `feel` combo (straight / dotted / triplet) and `spread`, plus the new `clock` input and the `out_l` / `out_r` jacks. `spread` only does anything while `out_l`/`out_r` are cabled; turn it from 1 to 0 and the bounce should fold into the middle.

*After the backend split (2026-09-28) — EYES more than EARS.*
Every offline render is bit-identical before and after the split (165/165),
so there's nothing new to *hear*. What renders can't reach is the GUI side:
hooks the app calls on the backend that now live in mixins, plus the
dropped-cable report. Also run `python examples/irs/generate_irs.py` once.
Test the exe too (it's the windowed build).
- [ ] App starts, a patch loads and plays, Stop/Start works, DSP% and the stream-health readout tick over.
- [ ] `sampler_breaks.json` / `sampler_scrub.json`. The waveform overview appears on the sampler panel (`sampler_overview`). Scrub still scrubs.
- [ ] `file_crossover_split.json`: the file player plays, and seek / rewind move the playhead. A track end is noticed (`file_player_finished`). Point `path` at a missing file: the status line names it (`media_load_failures`).
- [ ] `scope_tap.json`: the scope draws (`scope_window`).
- [ ] `record_a_take.json`: the disk writer records, and the .wav plays back in another player.
- [ ] `mic_karaoke_recorder.json` (needs a mic): the input device opens (`_resolve_mic_input`).
      *2026-11-19:* now ONE stereo disk_writer (`karaoke_take.wav`, in +
      in_r) instead of `recordingleft.wav` + `recordingright.wav`. Check the
      take opens as stereo in a player and the node reads `rec: stereo,
      dropped 0` -- then load the CPU (Chrome) mid-take and watch the count.
      *Partly done 2026-11-19:* a stereo take from his key_cv test patch
      read `rec: stereo, dropped 0`, and the file checked out: 2 channels,
      16-bit 44.1 kHz, 6.03 s = 519 whole blocks, L == R (fed the same
      osc), peak 0.300, no gaps. Still to do: under CPU load, and the mic.
- [ ] `convolver_reverb.json`: the IR loads and you hear the room.
- [ ] `keyboard_play.json` / `midi_lead.json`: notes play; in the MIDI one, the velocity-calibration dialog opens.
- [ ] **Dead-cable report.** Copy any example and hand-edit one cable's `dst_port` to `nope`, then open the copy. The status line reads "1 dead cable dropped (list in ...load_<time>_<name>.txt)". That file under `~/.pysynthrack/crashes/` names the cable and warns that saving drops it for good. In the exe this is the only place the list appears.

*The seventh batch (2026-10-12). Every example that changed.*
Audited like the sixth: every example rendered offline (8 s, block 512)
at the commit before the batch (df7b46c) and after it, and `render_audit
bisect` pinned each move to the commit that made it. **72 moved, 93 are
bit-identical (not listed), 1 is new.** Grouped by cause, loudest first;
the dB is the biggest difference relative to the example's own peak.
Anything that sounds wrong: one line here and Claude takes it from there.

**1. Genuinely different: the random LFO no longer skips a roll (2).**
The old render missed one sample-and-hold roll where a cycle ended
exactly on a block boundary, so every note after it played one value
late. Same sequence of values now, with nothing skipped (0b49cb9).
- [ ] `random_arp.json` (+6 dB)
- [ ] `sample_hold_arp.json` (+6 dB)

**2. Clock edges one sample EARLIER (38).** The clock's float phase
used to decide which side of an exact edge a sample landed on; it is an
integer count now (95f13ab). Every moved edge is exactly one sample
(about 23 µs) earlier, with no edge added or lost. The numbers are big
because an attack starts a sample sooner, but it should sound
**identical**. Flag any that don't.
- [ ] `sequencer_melody.json` (+6 dB)
- [ ] `chord_arp_factory.json` (+5 dB)
- [ ] `bitcrusher_lofi.json` (+4 dB)
- [ ] `delay_dub_echo.json` (+4 dB)
- [ ] `chorus_lush.json` (+2 dB)
- [ ] `resampler_tape_stop.json` (+2 dB)
- [ ] `autopan_pluck_bounce.json` (+1 dB)
- [ ] `clock_swing_breathe.json` (+1 dB)
- [ ] `cv_recorder_layers.json` (+1 dB)
- [ ] `sequencer_reverse_bars.json` (+1 dB)
- [ ] `clock_transport.json` (0 dB)
- [ ] `freeze_wide_wash.json` (0 dB)
- [ ] `granular_haze.json` (0 dB)
- [ ] `flanger_jet_sweep.json` (-3 dB)
- [ ] `granular_freeze.json` (-4 dB)
- [ ] `pluck_touch.json` (-4 dB)
- [ ] `distortion_drive.json` (-6 dB)
- [ ] `drum_machine.json` (-6 dB)
- [ ] `reverb_freeze_pad.json` (-6 dB)
- [ ] `granular_beat_repeat.json` (-7 dB)
- [ ] `freeze_chord_pad.json` (-8 dB)
- [ ] `matrix_feedback_echo.json` (-8 dB)
- [ ] `wind_duet.json` (-11 dB)
- [ ] `lfo_random_replay.json` (-19 dB)
- [ ] `fm_op_bell.json` (-21 dB)
- [ ] `wavetable_vowel_talk.json` (-21 dB)
- [ ] `fm_op_epiano.json` (-27 dB)
- [ ] `vowel_giant_child.json` (-31 dB)
- [ ] `vowel_robot_talk.json` (-31 dB)
- [ ] `vowel_talk.json` (-32 dB)
- [ ] `reverb_space.json` (-32 dB)
- [ ] `stereo_field_pluck.json` (-37 dB)
- [ ] `vinyl_dust.json` (-38 dB)
- [ ] `ring_mod_bells.json` (-39 dB)
- [ ] `adsr_velocity.json` (-41 dB)
- [ ] `flanger_jet.json` (-44 dB)
- [ ] `convolver_reverb.json` (-45 dB)
- [ ] `delay_freeze_stutter.json` (-58 dB)

**3. Random-LFO rolls one sample earlier (2).** Same values, the roll
lands on its exact period now (0b49cb9). Should sound identical.
- [ ] `krell_feedback.json` (-56 dB)
- [ ] `krell_machine.json` (-57 dB)

**4. Below hearing (30).** Expected identical; a quick play of one or
two per line is plenty.
- [ ] flanger/phaser `rate_cv` read per sample (35e64cb):
      `flanger_through_zero.json` (-74 dB), `phaser_sweep.json` (-97 dB).
- [ ] ADSR voices exact (f1e0fbd): `chord_legato_inversions.json`
      (-87 dB), `supersaw_chord_wall.json` (-92), `supersaw_detune_rise.json`
      (-97).
- [ ] pluck's float64 pitch mean (844aa92), -95 to -99 dB:
      `fg_eor_swell_strike`, `freeze_drone_breathe`, `granular_cloud`,
      `pluck_velocity`, `pluck_velocity_color`, `possibility_selector_kit`,
      `sequencer_pendulum`.
- [ ] Rounding only, -128 dB and quieter: the note sources' exact phase
      (572eee6): `cv_utility_demo`, `cvtofreq_bipolar_pendulum`,
      `file_crossover_split`, `mic_beatbox_crossover`,
      `mod_wheel_pitch_drone`, `police_siren`; the LFO's integer phase
      (0b49cb9): `ambient_bloom`, `bowed_cello`, `crossover_sweep`,
      `lfo_oscillator`, `mod_matrix`, `motion_eq_animated`,
      `motion_eq_breathe`, `ring_governor_auto`, `ring_governor_monitor`,
      `tilt_eq_seesaw`, `vibrato`, `warping_buffer_tape`.

**5. Played live, can't be heard offline.** Keyboard / MIDI voices now
use the oscillator's exact phase, and their envelopes count from each
slope (572eee6). A scripted performance over 28 of them measured
-138.5 dB at worst. ADSR voices start their decay 1-2 samples later
(f1e0fbd). Nothing to listen for, beyond the sixth batch's group 7.

**6. New** (see the hands-on checks): `scope_chaos_afterglow.json`.

*The sixth batch (2026-09-24). Every example that changed.*
Re-audited after the NaN fix: every example rendered offline (8 s, block
512) at the commit before the batch and at HEAD, plus a second pre-batch
render to confirm nothing is random run to run (nothing was). **80 moved,
84 are bit-identical (not listed — nothing to hear), 1 is new**, and 25
more can't be heard offline because they wait for your keys, MIDI or the
mic. The NaN fix moved none of them. Grouped loudest-first; the dB figure
is the biggest difference relative to the example's own peak. Anything that
sounds wrong: one line here and Claude takes it from there. (The audit is
`tools/render_audit.py`; its docstring has the whole session.)

**1. The new module**
- [ ] `autopan_pluck_bounce.json` — **module #101.** Alternate eighth-note plucks land left, then right, with no click at the flip; the reverb wash stays centred. The first note plays centred (before the clock lock). Try `shape` triangle / sine, `law` compromise, `tremolo` 1 (a mono tremolo). EYES: the autopan panel.

**2. Moved enough to hear — the oscillator's saw/square edges (17).** Naive
saw/square at integer-Hz pitches (110/220 Hz): the exact sample each
waveform edge lands on moved by one (about 22 µs), and the new one is the
correct one. The number is big because an edge is a jump of 1.0, but it
should sound **identical** — flag any that don't.
- [ ] `noise_gate_chop.json` (+6 dB)
- [ ] `meter_levels.json` (+5 dB)
- [ ] `mixer_crossfade_verb.json` (+5 dB)
- [ ] `parametric_eq_bass.json` (+1 dB)
- [ ] `tilt_eq_seesaw.json` (+1 dB)
- [ ] `transient_shaper_snap.json` (+1 dB)
- [ ] `limiter_brickwall.json` (0 dB)
- [ ] `phaser_sweep.json` (−1 dB) — the phaser's sweep is also exact across buffer sizes now.
- [ ] `meter_stereo_master.json` (−2 dB) — also has a chorus (`rate_cv` read per sample now).
- [ ] `motion_eq_focus.json` (−2 dB)
- [ ] `clock_swing_breathe.json` (−3 dB) — also a `clock_divider` (gates never merge now). Straight at 0 s, triplet at 10 s, straight at 20 s; the kick must not flutter.
- [ ] `sidechain_pump.json` (−3 dB)
- [ ] `distortion_drive.json` (−7 dB)
- [ ] `flanger_jet_sweep.json` (−7 dB) — also the flanger fix. **Play it at buffer 64:** the deepest sweep used to be clipped there and now reaches full depth.
- [ ] `flanger_through_zero.json` (−8 dB) — also the flanger fix.
- [ ] `freq_shifter_barberpole.json` (−10 dB)
- [ ] `fat_saw.json` (−17 dB)

**3. Moved enough to hear — pluck re-plucks (`carry` is on by default now) (11).**
A re-plucked string should now carry on under the new hit instead of
stepping. If one sounds worse, untick `carry` on that pluck node and say
which.
- [ ] `freeze_wide_wash.json` (−13 dB) — the loudest pluck mover, because the freeze holds the difference; freeze's quieter-partials change is in here too.
- [ ] `clock_transport.json` (−19 dB)
- [ ] `delay_freeze_stutter.json` (−23 dB) — the delay is also exact across buffer sizes now.
- [ ] `sequencer_pendulum.json` (−23 dB)
- [ ] `sequencer_reverse_bars.json` (−24 dB)
- [ ] `freeze_drone_breathe.json` (−33 dB) — the freeze's stereo image also reshuffled (which partials lean left vs right; same levels). Then put `size` on **65536** on `freeze_chord_pad.json`: the hold starts 93 ms after the gate (by design) — a longer, smoother moment?
- [ ] `pluck_velocity_color.json` (−35 dB)
- [ ] `possibility_selector_kit.json` (−36 dB)
- [ ] `pluck_velocity.json` (−37 dB)
- [ ] `reverb_freeze_pad.json` (−57 dB)

**4. The chorus**
- [ ] `chorus_lush.json` (−63 dB) — its `rate_cv` is read per sample now: the sweep's speed glides instead of stepping.

**5. Below hearing, but a quick play won't hurt (−88 to −95 dB) (3).** A
trace of the pluck change; should sound the same.
- [ ] `fg_eor_swell_strike.json` (−88 dB)
- [ ] `drift_wander.json` (−93 dB)

**6. Rounding only (−131 dB and quieter) (48).** Differences of about one
part in ten million — float rounding from the exact-phase and float64
voice-sum fixes. These should sound **identical**; a few seconds each
confirms it. (Several have their own listening notes further down — those
still stand.)
- [ ] `chord_arp_factory.json`
- [ ] `freeze_chord_pad.json`
- [ ] `shift_random_melody.json`
- [ ] `adsr_velocity.json`
- [ ] `organ_leslie.json` — also move the buffer slider while it plays: the rotor no longer resets.
- [ ] `lfo_retrigger.json`
- [ ] `sample_hold_prob_sweep.json`
- [ ] `stereo_field_pluck.json`
- [ ] `supersaw_detune_rise.json`
- [ ] `cv_math_delayed_vibrato.json`
- [ ] `delay_dub_echo.json`
- [ ] `krell_feedback.json`
- [ ] `reverb_space.json`
- [ ] `chaos_melody.json`
- [ ] `lfo_random_replay.json`
- [ ] `organ_scanner.json`
- [ ] `oscillator_pwm.json`
- [ ] `sample_hold_sometimes.json`
- [ ] `supersaw_chord_wall.json`
- [ ] `tape_cassette.json`
- [ ] `tape_stop_drop.json`
- [ ] `vibrato.json`
- [ ] `krell_machine.json`
- [ ] `vinyl_dust.json`
- [ ] `loudness_demo.json`
- [ ] `mod_matrix.json`
- [ ] `sequencer_melody.json`
- [ ] `phaser_envelope_sweep.json`
- [ ] `ambient_bloom.json`
- [ ] `ring_governor_auto.json`
- [ ] `ring_governor_monitor.json`
- [ ] `warping_buffer_tape.json`
- [ ] `mid_side_breathe.json`
- [ ] `flanger_jet.json`
- [ ] `pitch_shifter_harmony.json`
- [ ] `stereo_hard_pan.json`
- [ ] `filter_resonance_sweep.json`
- [ ] `key_trigger_latch_brake.json`
- [ ] **Oscillator note mode + key_cv semitones** (new 2026-11-20) -- on an
      oscillator, switch `tune` hz -> note: the pitch must not move (the
      `out:` readout stays put), `note` / `cents` light up and `freq` greys.
      Pick a few notes; nudge `cents` (A = 442 is +7.9) and watch `freq`
      follow; switch back to hz: still no jump. On a key_cv, switch `units`
      cv -> semitones: idle / active turn into x12 values and the output
      holds. Four keys of `2` semitones stacked should read A, B, C#, D#, F
      (from A4) on the readout with +0c.
- [ ] `key_cv_transpose.json` (new 2026-11-19; in semitones since 2026-11-20) --
      hold 1 (octave up), 2 (fifth up), 3 (drifts an octave down over 2 s); they add. Tap 4 to latch two octaves
      up over the lot (override), tap again to let go. Also try Learn on a
      fresh key_cv node, and `latch` mode.
      *Partly done 2026-11-19 (Matthew, "working well"):* Learn on three
      fresh nodes (E / W / Q) and `add` chaining into an oscillator --
      +0.1 each, +0.3 with all three held, confirmed in the recorded take
      (440 -> 541.7 Hz). Still to try: a slow `glide`, `latch`, `override`
      (key 4 in the example). Tip filed in MODULES.md terms: on a 1 V/oct
      `freq_cv`, 1/12 = a semitone, 7/12 a fifth, 0.1 is ~1.2 st.
      The oscillator's new `out:` readout shows each step live.
- [ ] `schmitt_lfo_clock.json`
- [ ] `resampler_tape_wobble.json`
- [ ] `crossover_sweep.json`
- [ ] `hello_sine.json`
- [ ] `ring_mod_bells.json`
- [ ] `saw_blep_vs_naive.json`
- [ ] `ad_kick.json`

**7. Can't be heard offline — they need your hands (25).** Each waits for a
key, MIDI or the mic, and each contains a module the batch touched. The
likeliest to sound different come first.
- [ ] `pluck_strings.json` — pluck `carry` is on now: re-pluck the same key fast and the string should carry on under the new hit.
- [ ] `organ_jazz.json` — has a chorus (`rate_cv` read per sample).
- [ ] Keyboard / MIDI voices — the oscillator's exact phase, and if the wave is set to a wavetable (`_wt`), its harmonic band is now chosen per sample. Should sound the same: `keyboard_play.json`, `keyboard_adsr.json`, `keyboard_filtered.json`, `keyboard_tremolo.json`, `filter_envelope.json`, `dual_mod_filter.json`, `envelope_follower_wah.json`, `fan_out.json`, `two_way_crossover.json`, `wah.json`, `record_a_take.json`, `cvtofreq_blip.json`, `midi_simple.json`, `midi_lead.json`, `mod_wheel_filter.json`, `pitch_bend.json`, `aftertouch_filter.json`, `poor_mans_theremin.json`.
- [ ] Oscillators behind a key or the mic — exact phase, should sound the same: `cv_gates_amp.json`, `cv_keyboard_external_voice.json`, `octaver_bass_lead.json`, `slew_portamento.json`, `vocoder_robot_choir.json`.

**8. Behaviour checks (no example file)**
- [ ] `clock_divider` — try `pw` 0.9 + `swing` 0.3 on `divn` into an ADSR: every gate should be its own note now.
- [ ] EYES: a CV meter on a broken (NaN) cable reads `nan` and holds its bar, and recovers when the cable does.
- [ ] EYES: the NaN guard at the speakers (new today). Oscillator into a mixer's `in1`, the mixer's `out` back into its own `in2` with `gain2` at 2, out to a speaker, and play: the speakers stay clean and the status bar says "Output: N block(s) carried NaN/inf and were silenced...".

*The new modules (seven):*
- [ ] `freeze_chord_pad.json` — **module #100.** Each sus2 chord plays a second, then hangs as a glassy pad for the rest of the bar and melts into the next. Is it a pad or a buzz? Try `smear` 1 (the wash), `pitch` -12 (a sub-pad under the organ), `size` 16384 (a longer, smoother moment), and the `freeze` tickbox under a held keyboard chord. EYES: the `size (fft)` combo, the `freeze (or gate)` tickbox.
- [ ] `bowed_cello.json` — does it read as a bowed string? Try `pressure` 0.8 (crunch), `position` 0.06 (sul ponticello), `body` 0 with the scope (the raw sawtooth). The 88% gates should re-bow without a gap.
- [ ] `wind_duet.json` — flute over reed. Flute `breath` 0.8 should go sharp and airy; reed `breath` 0.05 must NOT speak and 1.0 should choke — both on purpose. Is the flute a flute?
- [ ] `drift_wander.json` — the filter breathes with no corners (the scope shows the wander); the pluck lands exactly when the wander turns; the drone's 36-cent walk reads as an old oscillator, not vibrato. Try `glide` 0 (pure S&H) and `walk` with `step` 0.05.
- [ ] `cv_math_delayed_vibrato.json` — no wobble at each note's attack, full at the sustain (scope on the `mult` jack). Move the filter's cable from `max` to `min` / `avg` / `diff`.
- [ ] `cv_recorder_layers.json` — the loop that moves the filter changes every OTHER bar and never piles up. Then the real test: unpatch `in`, cable a `constant` 1.0 into `rec`, and turn the `value` slider — your gesture should come back every bar.
- [ ] `vowel_talk.json` — the talking pad: does the supersaw say A-E-I-O-U as the LFO sweeps? Try `voice` soprano vs bass, `resonance` 2.5 (more vowel), and a noise source instead of the supersaw (a whisper). EYES: the `vowel (A E I O U)` slider and the `voice` combo.
- [ ] `possibility_selector_kit.json` — whether x which drums + the harp. EYES: cells paint one hue per output (red / blue / green / purple), amber for `?` and subsets; right-click a cell opens FOUR checkboxes (never seen in a window yet).
- [ ] `possibility_reroll_divider.json` — kick and snare hold a take for four bars then re-decide on bar 5; the hat re-deals every bar.

*The love passes (thirty-one):*
- [ ] `noise_stereo_pair.json` — two brown tides, one per side (corr 0.09). Set **both seeds the same** and it should collapse to dead centre. Then sweep the new `corner` knob live on a brown: 2 Hz (distant thunder) to 40 Hz (tight wind) — it should not click.
- [ ] `vowel_robot_talk.json` — the 25 Hz buzz: does the audio-rate mouth read as a robot or as noise? EYES: the `cv_rate` combo and the five `f1..f5` Hz drags under `voice` custom.
- [ ] `clock_swing_breathe.json` — straight at 0 s, full triplet at 10 s, straight at 20 s, forever, over a kick that must NOT flutter (that's the divider fix). EYES: the `swing_cv_depth` drag.
- [ ] `freeze_drone_breathe.json` — a 743 ms capture (`size` 32768) with `latch` on: one trigger holds it, the next releases. Does the longer window read as "an average of a phrase"? EYES: `latch`, `width_cv_depth`, the extended `size` combo.
- [ ] `cv_recorder_oneshot.json` — a gesture fired as a one-shot at a different rate each time. Flip `speed` and `play_mode` live. EYES: the `play_mode` combo, `speed_cv_depth`.
- [ ] `pluck_touch.json` — soft notes dull AND round, accents bright and plucky. **Then the decision: untick `carry` and A/B a re-pluck** — with it on, a hit no longer interrupts the ringing string.
- [ ] `phaser_envelope_sweep.json` — the envelope phaser (every note drags the notches up 2.5 octaves). `flanger_jet.json` — through-zero at `spread` 1, one sweep every two bars. EYES: `division` / `spread` / `manual_depth` on both nodes.
- [ ] **A-B the two chaotic ones** — `bowed_cello.json` and `wind_duet.json` render differently after the CV sweep (exactly, where they were block-dependent before). Do they still sound right? If yes, nothing to do; if not, say so and I'll revert those two sites.
- [ ] `vowel_giant_child.json` — giant → child over 25 s while the mouth talks; does constant-Q read as "the same vowel, a different throat"? EYES: the `formant` drag + `formant_cv_depth` in the vowel block.
- [ ] `pluck_velocity_color.json` — the accents ring bright, the soft picks thud; A/B by flipping `vel_color` 0.8 → 0. Then `midi_input.velocity_cv -> pluck.vel` live.
- [ ] `lfo_random_replay.json` — the same 12-step random wah every 2 s bar: does the written-down accident read musically? EYES: `seed` on the lfo node — SEEN 2026-09-20 in a screenshot of Matthew's LFO-into-LFO siren patch (two lfo nodes with `reset` jack, `phase` `0.00 cyc`, `seed` 0; the oscillator's `pw_cv` jack, `pulse_width` and `pw_cv_depth` `0.50 width/unit`): every widget paints, ASCII, bounded. The live-drag checks (phase re-anchoring on a running LFO) and all ears items remain.
- [ ] `sample_hold_prob_sweep.json` — the melody frees up around 5 s and gets stuck around 15 s, every 20 s. EYES: the `prob_cv_depth` drag and the new jack.
- [ ] `clock_swing.json` — a 0.3 shuffle on the hats against a dead-straight `div4` kick; does it swing? EYES: the `swing (0.33 = triplet)` slider.
- [ ] `sequencer_reverse_bars.json` — the palindrome: bar 1 up, bar 2 its mirror. Try `direction` pendulum on it (the gate turns it around at the bar lines). EYES: the third jack on both sequencer panels.
- [ ] `freeze_wide_wash.json` — each phrase blooms into a wide wash that dies in six seconds; `width` 0 vs 0.8 on the chord pad — wide, or just louder? EYES: the two new jacks, `width`, `decay (0 = forever)`.
- [ ] `cv_recorder_backwards.json` — the wobble freezes on each downbeat, alternate bars run backwards; flip `speed` to `2x` and `0.5x` live. EYES: `reverse (or gate)` + `speed (play; rec is 1x)`; a live checkbox flip mid-loop turns the loop around with no jump.
- [ ] EYES only: the `freeze (or gate)` tickbox on the reverb and delay panels — tick with nothing patched, the pad / stutter hangs; untick, it releases.
- [ ] `noise_brown_surf.json` — brown noise as surf: does the 10 Hz leak read as waves, or does it want a `corner` knob? Switch `color` to violet (hiss) and set two seeds the same on a stereo pair. EYES: the four-item `color` combo + `seed` on the noise node; pluck's `color` slider unchanged.
- [ ] `sample_hold_sometimes.json` — a random line that repeats notes (prob 0.6); the 50 ms glide is a zip through the scale — should it sit AFTER the quantizer instead? Flip `mode` to track with a long-pulse clock. EYES: the `mode` combo shows sample/track (not the filter's modes).
- [ ] `clock_transport.json` — two bars on, one held, the A-B-C-A figure snapping to the bar line; is the ±2% breath gentle or a stumble (0.02 if so)? EYES: three new jacks on every clock node in 57 patches — panels still look right?
- [ ] `organ_scanner.json` — the scanner on c3: is it a Hammond? Flip v1 / v3 / c1 live under a held chord — the 40 ms crossfade should be invisible. EYES: the `vibrato` combo.
- [ ] `tape_stop_drop.json` — dive / halt / spin-up every 8 s. Is linear-in-speed the right coast, or does a slow-then-fast feel more like a deck? At `mix` 0.5 the doubling after a stop is the documented physics.
- [ ] `lfo_retrigger.json` — every note opens at the top of its tremolo (unpatch `sequencer.gate -> lfo.reset` to hear it go back to drifting). EYES: drag the `phase` slider on a running LFO — it re-anchors live.
- [ ] `filter_resonance_sweep.json` — the peak breathes on its own cycle whatever the cutoff does. EYES: `res_cv_depth` reads "dbl/unit" beside `cv_depth`'s "oct/unit".
- [ ] `oscillator_pwm.json` — the PWM pad. No pumping at the width extremes (DC-compensated), no zipper under the faster LFO. EYES: `pulse_width` slider + `pw_cv_depth` on the oscillator panel.
- [ ] `adsr_velocity.json` — accents loud-loud-mid-soft-soft-soft-mid-loud, hard notes brighter too. Then the live one: `midi_input.velocity_cv -> adsr.vel` on the real keyboard.
- [ ] `reverb_freeze_pad.json` — the Cmaj7 strum hangs as a pad between strikes. Is the 10 ms catch fast enough; is the bypassed-damping pad too bright?
- [ ] `sequencer_pendulum.json` — the pendulum line on eighths against a `random` hat bar that REPLAYS every reset (its step pitches are the accents). EYES: the `direction` combo + `seed` on the sequencer node and above the fader bank on `fader_seq`.
- [ ] `delay_freeze_stutter.json` — the 187.5 ms dotted-sixteenth hold reads as a tumbling beat-repeat, the phrase over it clearly dry. Freeze a sustained tone whose period doesn't divide the delay: the lap seam should be a smooth wobble, not a tick.
- [ ] `supersaw_detune_rise.json` — the riser: does the exponential rise open late enough; does the filter's 2.8-octave sweep want more or less? EYES: `detune_cv_depth` is bipolar (-2..2 "det/unit") so a negative depth is a falling riser.
- [ ] `mid_side_bass_mono.json` — toggle `side_hp` 120 vs 0 live: the sub should snap to the middle and the pad should NOT narrow. (`mid_side_breathe.json` is bit-exact unchanged.)
- [ ] `pluck_velocity.json` — do the accents breathe; is 0.3 too quiet a floor? Then `midi_input.velocity_cv -> pluck.vel` on the keyboard.

*Still owed from earlier sessions:*
- [ ] `fg_eor_swell_strike.json` — swell then strike, one gesture? Is the 12 s starter poke audible?
- [ ] `krell_feedback.json` + `envelope_follower_wah.json` — the real krell self-patch and the self-wah (alive since the door). EYES: the closing cable paints AMBER and thicker, the toolbar reads `loops 1`, drawing a loop live puts "Loop closed: ..." in the status bar.
- [ ] **2026-09-16, slice 3:** `granular_freeze.json` — play, **tap F**,
      the last 2 s hang while the LFO scans them; tap again. Does the
      freeze edge click (grains at the head hold their last sample)?
      And `granular_beat_repeat.json` — 2 s recording / 2 s held and
      re-cut at sixteenths; is `mix` 0.6 the right balance, or is the
      `mix` 1 "only the repeats" version the one? (The rest of the
      2026-09-11 bank was heard 2026-10-05.)
- [ ] **Matthew's question, 2026-10-05, on `granular_haze.json`:** "same
      as granular haze but different samples?" (written beside the file;
      probably meant `granular_cloud`, the entry before it). Not answered
      yet: say which, and Claude takes it from there.
- [ ] EYES: `modal_mallets.json` — the xy scope should draw a cloud when
      `spread` is up, not a line. (Heard 2026-10-05.)
- [ ] Sampler EYES: the `mode` dropdown (one_shot / gated / loop —
      `gated` was unreachable until 08-30), the waveform face, and the
      `reverse` / `antialias` tickboxes; then
      `midi_input.velocity_cv -> sampler.vel` on the keyboard.
      (`sampler_mellotron` and `sampler_scrub` heard 2026-10-05.)

*Hands-on checks outside the examples:*
- [ ] **EARS (headphones): the stereo pitch_shifter on the song patch** (new
      2026-11-19) — in the patch with two pitch_shifters, delete
      pitch_shifter #7 and rewire #6: `in` <- parametric_eq #4 `out`,
      `in_r` <- parametric_eq #5 `out`, `out_l` -> tape #9 `in`, `out_r`
      -> tape #10 `in`; cv_offset stays on `pitch_cv`. Put `grain_size`
      back to 50 (the 150 workaround is no longer needed). Play a song
      with deep bass, turn the offset knob down a few semitones and back
      while something else loads the CPU. Expected: left and right stay
      together throughout; the shifted sound is otherwise the same.
      Report any splice that is louder on one side than the other (one
      shared splice is a compromise when the sides differ a lot).
      *Reopened the same evening:* the "Sounds good" was on the laptop's
      speakers, which do stereo no justice; Matthew will judge left
      against right on headphones (planned for 2026-11-19 night).
- [ ] **EARS (headphones): the stereo tape and EQ on the song patch** (new
      2026-11-19) -- collapse the song patch to one node per stage: one
      parametric_eq (`in` / `in_r` -> `out` / `out_r`, then one set of
      knobs), the stereo pitch_shifter, one tape (`out_l`/`out_r` ->
      `in` / `in_r`, `out` / `out_r` -> the meter and the speaker), the
      key_trigger still on `stop`. Turn the tape's `flutter` and `drift`
      up: the image should wobble as one, staying centred, not smear or
      wander side to side. Hit the stop: both sides dive and climb
      together. With `hiss` up, the hiss should sit wide (each side its
      own), not as a mono line in the middle.
- [ ] **HANDS + EYES: the buffered sink's fallback** (new 2026-10-12)
      — `ring_governor_monitor.json`, `buffer_size` 8192, Start: if the
      Realtek refuses 8192 the node's second line reads `device block
      N - 8192 would not open` and the status bar says so once; back
      to 1024 while running and the line goes. Save a copy with
      `"device": "NoSuchDevice"`: the node should read `buffer:
      could not open the device` in red while the rest plays. Later,
      the same at 8192 on the HDMI display.
- [ ] **EYES: scope afterglow** (new 2026-10-12) —
      `scope_chaos_afterglow.json` (silent on purpose), Start: the
      Lorenz butterfly, both wings, glowing. Untick `afterglow` (snaps
      to one sparse trace), tick again; drag `glow_frames` 2..16; try
      `mode` mono and dual; the DSP / xrun readouts shouldn't move.
- [ ] **Does the GUI-lockup audio freeze still happen?** (2026-10-12)
      The scope's repaint took ~100 ms per trace per frame on a slow
      sweep (mono/dual at 500 ms/div), holding the GIL the audio
      callback needs; it's ~0.1 ms now (20e123a). If a scope was open
      when the freezes happened, this was a suspect. Worth noticing
      before the off-thread planning session.
- [ ] **HANDS + EYES: `disk_writer`** (new 2026-10-10) — load
      `record_a_take.json`, play, Stop: the status bar should read
      `Recording -> ...Music\PySynthRack\take_01.wav` and the file
      should be there. Then click **Browse...** (opens in that folder,
      `.wav` only), type a new name, and tick **timestamp (new file per
      take)**: each Start should leave its own dated file. Your old
      `recordingleft/right.wav` and `take_01.wav` in the repo root are
      from the old cwd rule. Keep or delete them, your call.
- [ ] **Governor on a second clock** (meatthread0) — re-run
      `ring_governor_monitor.json` (ships at -4) with the buffered
      out's `device` set to a card OTHER than the main Realtek (the
      "HD Audio" device the warping-sink eyeball used on 2026-07-18,
      often a monitor's HDMI audio). Does fill still hold around half
      over a few minutes, and does -4 stay steady when the clocks
      really drift? *Split 2026-10-10 from the governor eyeball, which
      passed on the shared-clock case (archived).* Matthew has no second
      card right now; the plan is an **HDMI display** (its audio shows
      up as its own device: hit Refresh on the node). A display with no
      speakers still answers the question through the `fill` readout.
- [x] **Stream-health reading under load** (meatthread0, pending since
      2026-07-20) — run it under load (load some Chrome tabs) and report
      `DSP%` / `xrun` / `api` together; that reading decides between
      "Off-thread audio rendering" and "Host-API / device selection"
      under Later / wishlist. *Hoisted 2026-10-10 from the archived
      "Stream-health readout" entry.*
      **Done 2026-11-19:** under real load (four Chrome windows running a
      game on auto-play, plus the synth playing a file through 2 EQs, 2
      pitch_shifters and 2 tapes) the readout sat at `DSP 15%`, `xrun 0`,
      `api MME`, and Matthew heard no skipping. No underflows means no
      case today for off-thread rendering on throughput or jitter
      grounds. The GUI-lockup freeze (the check above) is a separate
      question this reading did not exercise.
- [ ] **EYES: the app icon** — the taskbar / title-bar icon in a real
      Windows build. *Hoisted 2026-10-10 from the archived "App icon"
      entry (2026-09-25).*

## Open defects

*From the spec extraction (2026-11-26); § numbers point into [docs/spec/FINDINGS.md](docs/spec/FINDINGS.md):*
- [ ] **Mismatched voice row counts silence everything** — e.g. keyboard audio
      into a `vca` with a 4-row chord envelope; pick one rule. §1.2, §3.2
- [ ] **A render crash is silent in the GUI** — say so in the status bar; a
      recompile clears the latch, but the next block fails again. §1.1
- [ ] **Scrub NaN/inf on per-sample CV and audio paths** — one bad sample
      sticks in the oscillators, delay, limiter, EQs and more. §1.5, §1.6
- [ ] **Opening a patch inherits the old patch's runtime state** — clock
      phase, sequencer step, loops, a meter's NaN; start fresh. §2.1
- [ ] **Delete fires while a path field is being edited** — the selected
      nodes go too, and note keys play while typing. §2.43
- [ ] **One-file exe: Open and Save start in the temp folder** — a patch
      saved there is gone when the app exits. §2.52
- [ ] **`midi_input` on the auto device reopens at every compile** — any
      edit while playing cuts held notes and resets the wheels. §2.9
- [ ] **`pitch_shifter`'s dry drifts after any shift change** — a partial
      `mix` slaps back once the pitch has moved. §2.31
- [ ] **A failed `convolver` IR load retries every block, unreported** — a
      new loader thread each block. §2.36
- [ ] **The `;` key is dead** — add `Colon` to both key maps and pick its
      saved name. §2.42, §3.14
- [ ] **Changing octave while a key is held strands the note** — keyboard,
      cv_keyboard, midi_input. §2.10
- [ ] **Leaving `mix` 0 replays stale audio** — convolver, tape,
      distortion, waveshaper, freq_shifter. §2.30

*Block-size exactness (the recurring defect class):*
- [ ] **`delay_freeze_stutter.json` is not exact across block sizes**
      (found 2026-11-11 while verifying the delay build). On main
      (e61daa4), 651,264 of 705,536 stereo samples differ between block
      100 and block 512, max 0.061, over 8 s. The listening note above says
      the delay itself is exact now, and the delay examples without a freeze
      gate match bit for bit, so the cause is in the chain feeding it: two
      `clock`s, `sequencer`, `pluck`, and `logic` `not_a` into the delay's
      `freeze`. Not yet located. Bisect by module (render sub-patches at
      100/512), then fix with the usual recipe. A fix will move this
      example's render. Compare the overlapping frames of `master`
      (`render_audit compare` reports inf when lengths differ).
      *Retested 2026-11-11 on the channel-timing scope's commit (9100b6b),
      as Matthew asked:* unchanged, 651,264 differ, max 0.0606. The scope
      is docs only, and the drift it found is the buffered sink's per-side
      stretch engines, not the clock, so that work won't fix this one.
      *Narrowed the same day* (variants rendered at 100 vs 512):
      - **Not the clock's fractional period.** Clock 1 on `division` 2
        (a whole 11025 samples) still differs, by 595,606 samples, max 0.010.
      - **Not the freeze gate.** With the freeze cable removed, 651,260
        still differ.
      - **Not the delay.** With delay `mix` 0 (dry pluck only), a
        whole-number clock and no freeze, 418,740 still differ, max 0.021.
      - **So it's the clock → sequencer → pluck (`pitch_cv` + `trigger`)
        chain.** Yet `pluck_*` and `sequencer_*` examples are exact on
        their own, so look at what this patch does that those don't.
      - **The class is wider.** Of the 19 examples that use a pluck, 12
        differ at 100 vs 512: `fg_eor_swell_strike` (max 0.56),
        `pitch_shifter_shimmer` (0.31), `freeze_wide_wash` (0.13), the three
        granulars, `reverb_freeze_pad`, `freeze_drone_breathe`,
        `drift_wander`, plus two at about 1e-6. Many go through renderers
        already listed in the block-size memory. **Start the fix with a
        100-vs-512 sweep of every example**, rather than this one alone.
- [ ] **No epoch wrap on the no-CV oscillator/organ phase** — precision
      erodes to ~−116 dB after 24 h of running. Low priority.
      *Plain English (2026-10-10, for Matthew):* with no CV patched, the
      oscillator's phase is "start + step × samples since the frequency
      last changed" (the organ's scanner counts from Start). That count
      just keeps growing. Nothing ends, overflows or reverses. But a
      float64 has a fixed number of digits, so the bigger the count, the
      fewer are left for the fraction the waveform actually uses. The
      result is a faint noise floor that rises slowly, about −116 dB
      after a day held unchanged, which reaches 16-bit's −96 dB after
      roughly ten days. Touching the frequency resets the count. The fix
      (the CV path already does it, `_OSC_EPOCH`) is to fold the count
      back every 65,536 samples, like a clock hand going past 12; the
      wave continues seamlessly. Cheap, but it touches the oscillator's
      fast path, so it needs the reference-render recipe. Matthew: "we
      might even keep this". Keep it low priority.
      *2026-10-12:* the no-CV phase now lives in `_osc_mono_phase`,
      shared by the oscillator, cv_to_frequency, keyboard and
      midi_input, so one fix covers all four. The clock, LFO and
      chorus counts (integer since the seventh batch) also grow
      without bound; harmless at LFO rates.

*Examples:*
- [ ] **Example health (pre-existing, from the audit):** `organ_leslie`,
      `noise_hat` and `clock_divider_swing` hit full scale in their
      first 8 s; `resampler_tape_stop` carries a 0.083 DC offset.
      *2026-10-12 audit:* `resampler_tape_stop`'s DC reads 0.101 now
      (the clock fix moved its edges a sample); the full-scale three
      are unchanged.

*UI:*
- [ ] **Zoom feeds back through the widgets it scales** — reported by Matthew
      2026-10-18, in his words: "when you adjust the zoom you adjust the widget
      size and that then adjusts the zoom again". `_apply_zoom` works by
      `set_global_font_scale`, which resizes *every* widget — the toolbar's
      zoom slider and the canvas included — so the control you zoom with
      changes size under the pointer. Hypotheses, in the order to check with
      eyes on the window: (a) the slider is rescaled mid-drag, so the same
      pointer position maps to a new percent and the drag re-fires;
      (b) Ctrl+wheel over the canvas — after one step a grown widget lands
      under the pointer and the next notch is read as a param wheel, or the
      other way round; (c) something on the resize path. Fix shape: keep the
      toolbar at a fixed font (bind it its own font, or scale only the node
      editor's font), and/or apply the slider on release; add a re-entrancy
      guard either way. The midiseq grid takes the lesson as a rule: zoom
      scales the drawing, never the widgets.

*Audio I/O:*
- [ ] **Left and right drift apart on a governed buffered speaker under
      load** (scoped 2026-11-11 on Fable 5.2: `docs/channel-timing-scope.md`
      on main since a2c6475, cherry-picked from the scope branch). The
      governor stretches each side with its own WSOLA engine
      (`numpy_backend.py`, the `_sink_stretch` pair; the supervisor checked
      the code), and under load the two sides splice at different points.
      They can stay up to 25 ms apart afterwards. Measured offline and on
      real streams on the laptop; not yet run on Matthew's desktop.
      **Workaround today:** untick `auto_govern` or use the warping sink;
      re-ticking `auto_govern` pulls drifted sides back. **Recommended fix:**
      one splice decision for both sides (S, one session). The doc has five
      questions for Matthew and five desktop checks; the first check takes
      three minutes and confirms the cause. **Planned 2026-11-11:**
      `docs/channel-timing-plan.md` on `claude/channel-timing-scope-afe939`
      (c7add01, not on main). The prototype gives a 0 ms gap and is
      sample-identical where sides match. It waits on Matthew: an A/B
      listening pair (sent from that session) and three calls (louder side
      leads the score; correct the latency docstring; leave the governor's
      law alone), answered in that session.
      *Update:* **BUILT AND ON MAIN 2026-11-11** (16c5ba8; the 11-18 exe
      has it): both sides now cut every grain at the same spot. Still open:
      his ears and the desktop check under load.
- [ ] **Buffered speaker drops at `buffers` 2** (Matthew's screenshot,
      2026-11-22: `drop 3` at buffer_size 2048, device_block 1024, buffers
      2, DirectSound, `auto_govern` on). *Diagnosed* in a subsession: the
      host APIs call back in bursts. The main MME stream renders 3 x 512 at
      once, and DirectSound pulls 2 x 1024, so the fill swings about 82 ms.
      A 4096 ring primed half full has 46 ms of room above the middle, and
      the drop-oldest overrun is the click. No governor setting fixes
      buffers 2. **Workaround:** `buffers` 4, or for low latency
      `WASAPI: Speakers (Realtek(R) Audio)` with device_block 512,
      buffer_size 1024, buffers 6 (about 93 ms against about 333 ms). The
      default 512 x 8 is also a 4096 ring and short on the laptop.
      **Landed 2026-11-25 (e77ef64):** the sink measures its swing, and the
      node adds `ring short: swing N ms - try buffers M` when the ring holds
      less than twice it. Still open:
      - [ ] **EYES:** the `ring short` line shows on the node about a second
            after Start at buffers 2, says buffers 4, and goes away at 4.
      - [ ] The opt-in auto ring (grow to twice the swing by itself). Held
            at Matthew's word.
      - [ ] [`docs/low-latency-plan.md`](docs/low-latency-plan.md): a staged
            build plan, planned and not built (on main 2026-11-25, 8de211d).
            Its first step, a `main_host_api` setting, is the big lever: the
            main stream on WASAPI fell from 209 ms to 23 ms in a probe.
- [x] **Two pitch_shifters, one per side, drift left against right**
      (found 2026-11-19 in a planning session, on Matthew's patch:
      file_player -> parametric_eq x2 -> pitch_shifter x2 -> tape x2 ->
      buffered sink, "falls in and out of stereo sync a few times per
      song"). Each pitch_shifter's WSOLA engine makes two choices from its
      own side's audio only: (1) the deep-bass regrain (`_ps_shift`: a new
      grain length, and with it a new delay, when the period detector hears
      below ~42 Hz), and (2) the splice search, at any pitch other than
      exactly 0 st (the buffered sink's bug class, fixed there 2026-11-11).
      Measured offline on a clone of d27cf1a (60 s, bass mostly left, mid
      mostly right, both EQs +24 dB at 20 Hz as in his patch): at 0 st the
      two engines' delays differed by up to 46 ms either way, by over 1 ms
      in 77% of blocks, and went back to 0 when both returned to the base
      grain. Controls gave exactly 0: regrain switched off, or the same
      signal both sides. At `grain_size` 150 (never regrains) 0 st holds,
      but -2 st or -0.3 st puts the two sides' grains up to ~3000 samples
      apart, with a median offset of 3 to 7 ms by the end. A pull-based
      engine or a C# port of the same algorithm drifts the same way.
      **Fix:** a stereo pitch_shifter (an `in_r` jack) on the existing
      `_GrainShifterPair`, with ONE regrain decision for both sides (S-M,
      one session; `out_l`/`out_r` already belong to the harmony spread,
      so the port names need a call). **Workaround today:** `grain_size`
      150 on both keeps the sides together while the pitch stays at
      exactly 0. Related: `tape` seeds its wow/flutter/drift generators per
      module id, so two tapes with those above 0 wobble independently.
      *Matthew, same day:* with `grain_size` 150 on both, no desync heard
      through most of a song (Pyramid Song; DSP 13%, xrun 0, api MME). In
      his experience load raises the chance of a split. Nothing in this
      chain reads the clock and the file had finished decoding, so load
      cannot change what the engines decide; a load-only split was the
      buffered sink's signature, and that sink sat idle in this patch.
      If a split still follows load once the stereo pitch_shifter is in,
      look for a second cause.
      **BUILT 2026-11-19:** the `in_r` jack (stereo mode). With it
      patched each voice runs one `_GrainShifterPair` and one regrain
      decision (the deeper side decides), so every grain is cut at the
      same spot on both sides; `out`/`out_l` = the `in` side, `out_r` =
      the `in_r` side, `spread` inert. `in_r` empty = the mono module,
      untouched (render audit: moved 0). Measured in
      `tests/test_pitch_shifter_stereo.py`: two mono modules 23-30 ms
      apart on one-sided deep bass at 0 st and up to 15 ms apart while
      the pitch turns 0 -> -3 st; one stereo module 0 in both. Same
      signal both sides = the mono render (0.0 difference here, 1e-6 in
      the test for other BLAS builds). His ears: Hands-on checks.
- [ ] **Found during that scope, not reproduced by the supervisor:**
      (a) 3 of 12 device names in the sink's dropdown won't open on the
      laptop ("Multiple output devices found"); (b) `disk_writer` drops
      blocks without saying so [*shown on the node, and a stereo take drops
      both sides together, since 2026-11-19*], so a left file and a right file can part
      under load (read in the code, not reproduced); (c) the governed
      path's latency measures 93-112 ms, not the documented 50 ms.

## Decisions waiting on Matthew

Calls, not bugs: each waits on a yes, a no or a which.

*From the spec extraction (2026-11-26):*
- [ ] **C# or C++?** The contract for the rebuild is written in `docs/spec/`:
      102 module files plus the engine and app-shell chapters. It doesn't
      depend on either language. Patch files stay compatible if the rebuild
      keeps the keys and port names.
- [ ] **Settle the conventions the modules disagree on**
      (`docs/spec/FINDINGS.md` §3), once, for the Python and the rebuild
      alike: sum vs mean for multi-voice CVs, six different row-count
      mismatch rules, seed 0 (unseeded or deterministic), CV inputs without
      a depth knob, bypasses that freeze their detectors, and the saved
      name for the `;` key.
- [ ] **Hold the spec in CI?** A `tests/test_spec_coverage.py` that runs
      `tools/spec_check.py check`, like `test_docs_coverage`, would fail any
      commit that changes a module's ports, keys or defaults without
      touching its spec file. For now it is a recipe step (MODULES.md
      step 8).

*From the rebuild design (2026-11-27), recorded in [docs/spec/rebuild-decisions.md](docs/spec/rebuild-decisions.md):*
- [x] **R1, gate ports become cv ports: decided 2026-11-27.** It applies
      to the rebuild only, and the Python keeps its `gate` kind. Each module
      shows its threshold pair as two small fields next to the gate jacks
      (0.6 / 0.4). Every gate and trigger wire, clocks included, gets one
      colour of its own, apart from cv and audio.
- [x] **R2, several audio devices in one patch: decided 2026-11-27.** The
      timing comes from any audio device, picked per patch (default: the
      main output). The processor clock is the referee, timestamping every
      device callback. The processor clock as the timing source is left out
      of the first version; see the talk-through under Plan together
      first.

*From the seventh batch (2026-10-12):*
- [x] **`adsr`: exact stage TIMES?** Both paths end a stage when the
      per-sample sum reaches its target, so a 20 ms attack can take
      883 samples, not 882 (exact and block-size-proof, just not an
      integer count). Counting stages by integer sample number (as
      `_gate_ramp_env` does) would make times exact but move EVERY
      ADSR example, mono included. A later pass, or leave it?
      **Decided 2026-11-20 -- leave it** (Matthew: "its not to be used as
      a governor like anyways"). A sample of attack is inaudible and the
      envelope is block-size-proof as it stands.
- [x] **Buffered sink, Phase 2:** should `buffer_size` 2048-8192
      always mean a big ring with a modest device chunk, even when the
      device accepts the big chunk? (a) cap the device block at 1024
      (default untouched; less PortAudio-side buffering, which
      Bluetooth may want); (b) a separate `device_block` param (auto /
      64..8192, default = buffer_size); (c) leave Phase 1 as is. The
      agent leans (c) or (b).
      **Decided 2026-11-20 -- (b), with a time readout** (Matthew: "b add
      a separate device blocksize if you can easily also offer up as
      status the current buffer size and length in time so you can use it
      to do a little prediction"). `device_block` auto (= buffer_size, as
      before) or 64..8192; the node's second line reads `queued 83.6 of
      185.8 ms  dev block 512 = 11.6 ms`.
- [x] **The A440 edge flip:** keyboard / MIDI / cv_to_frequency now
      land every 4410th sample exactly on the waveform's edge at
      440 Hz, so a plain (non-blep) saw or square flips a full step
      there. Same as the oscillator since 2026-09-24. Acceptable?
      **Decided 2026-11-20 -- accepted.** Matthew asked whether it means
      the phase is not exact to the output rate: it is exact (440 x 4410
      / 44100 is a whole 44 cycles, so the phase lands ON the edge); the
      step is the naive shape's own aliasing showing up on a sample
      boundary. The `_blep` / `_wt` shapes smooth it.
- [x] **Clock: the first period is one sample short.** The clock
      reads samples 1..n, so 120 BPM quarters land at 22049, 44099...
      Reading 0..n-1 puts every edge on the period exactly, but moves
      every edge in all 78 clock examples one sample LATER. Do it, or
      leave it?
      **Decided 2026-11-20 -- done** (Matthew: "yes please"). Edges now
      at 0, 22050, 44100. Verified on every clock in every example (98
      clocks in 79 examples, 5160 edges, old vs new tapped): each edge
      moved exactly +1 relative to the restart before it, a pulse ON a
      restart did not move, a clock restarted by another clock moves +2
      in all (its restart moved too). Two edges explained: a fall cut by
      `run` (the run source moved), and one edge under a drifting
      `bpm_cv` where a sub-sample tempo difference flips a rounding. A
      synced `delay` now reads the true two-period span (11025, was 11024).
- [x] **Scope afterglow:** linear fade (now) or a phosphor-style
      exponential one? Is a silent example right, and does
      `glow_frames` counting the live trace read naturally (default 8,
      the example uses 16)?
      **Decided 2026-11-20 -- phosphor** (Matthew: "love the phosphor in
      my crts"). Same ends (255 live, 255/frames oldest), a constant
      fraction kept per repaint between them (74% at 8, 83% at 16). The
      silent example and the live-trace-counting `glow_frames` drew no
      objection, so they stay as they are.

- [x] **EARS DECISION: `_wt` band follows the HIGHEST voice**, so a low
      voice in a chord loses harmonics. Per-voice bands are more correct
      but change how steady poly `_wt` patches sound.
      **Decided 2026-11-20 -- per voice** (Matthew: "up to you"; Claude's
      call). Clean and cheap: one gather per element instead of per sample,
      +43 us on a 16-voice chord block (0.4% of the budget), unison and
      single rows unchanged. A voice in a chord renders exactly as it does
      alone; a single row is still mono bit for bit. No example uses `_wt`,
      so no example moved; a maj7 switched to `saw_wt` moves -32 dB close,
      -28 dB spread -- wide voicings are where it shows.
- [x] **Question, not a defect: loop-mode voice slots that were never
      triggered stay parked** (noticed 2026-09-14). The voice path's
      idle-skip runs before the kernel's "kick out of idle", so a poly
      keyboard into a `loop`-mode fgen only loops the slots that have
      been played once; the mono path free-runs unpatched. Defensible
      (sixteen free-running kernels cost the full ~35% whether or not
      anyone is playing). Decide whether that asymmetry should be
      documented as-is or changed; do not change it silently.
      **Decided 2026-11-20 -- documented as-is** (Matthew: "yes please").
      MODULES.md's function_generator "How it works", the renderer
      docstring, and a comment at the idle-skip itself.
- [x] **`rotary` `fast` switch lands on a block boundary** (block-majority
      read). A vote over fixed 64-sample windows would make it exact at
      ~1.3 ms latency. A call, not a bug.
      **Decided 2026-11-20 -- accepted as is.** A Leslie's horns take
      seconds to change speed; a block of switch latency is lost in it.
- [x] **`freeze`: stage 32768 too** (a 2048-sample delay, worst block
      ~25% from 46%) — shifts `freeze_drone_breathe`'s timing. Offered.
      **Decided 2026-11-20 -- done** (Matthew: "please"). Measured better
      than offered: the capture block with `width` 5.1 ms (44%) -> 1.9 ms
      (16%), mono 3.5 -> 1.6 ms. `freeze_drone_breathe` is bit-identical
      up to its freeze edge and its hold starts 46 ms later.
- [x] **`lfo` `seed`: a `phase` knob move counts as a reset and so
      re-seeds** a seeded `random` LFO — decide whether that is wanted.
      *Hoisted 2026-10-10 from the archived "`lfo` — `seed`" entry
      (2026-09-20).*
      **Decided 2026-11-20 -- not wanted:** the knob still re-anchors the
      phase and rolls a value (unseeded LFOs unchanged), but only an edge on
      the `reset` input re-seeds; a seeded LFO's knob move takes the next
      draw of its stream. Mono and voice paths; `TestPhaseKnobDoesNotReseed`.
- [x] **Backend preference: pyo still wins when installed.**
      `audio/__init__.py` `_PREFERENCE = ("pyo", "numpy")`, so anyone who
      takes the README's optional "also try pyo" install step gets a GUI
      where most of the 101 modules are silent stubs. The README does say
      so ("The app selects `pyo` when it's installed"), but it also calls
      numpy the default and pyo is parked. Flip to numpy-first (pyo by
      `PYSYNTHRACK_BACKEND=pyo` only), or keep it as is? *Surfaced
      2026-10-10 by the MODULE_IDEAS realignment.*
      **Decided 2026-11-20 -- flipped:** `_PREFERENCE = ("numpy", "pyo")`.
      pyo by `--backend pyo` (already a command-line option) or
      `PYSYNTHRACK_BACKEND=pyo`, or as the fallback when numpy's audio is
      missing. README + architecture.md say so. Matthew would like a live
      switch in the GUI too -- filed under Later / wishlist.

## Plan together first

Matthew wants to scope and plan these with Claude in a planning
session before anything is built. Don't build ahead.

- [ ] **Clocks beyond R2, for the rebuild: talk it through first**
      (Matthew, 2026-11-27: "actually talk with me on this"). Four ideas,
      with the R2 entry in
      [docs/spec/rebuild-decisions.md](docs/spec/rebuild-decisions.md) as
      the starting point:
      - the processor clock as a timing source after all;
      - each source's timing as a signal you can patch, e.g. a device
        module's measured rate as a cv output;
      - a stretch output that follows an external clock: Paulstretch for
        extreme stretches, a finer method near 1×. A live input can't be
        played slower forever without falling behind, so it would stretch
        a captured slice;
      - independent loops running on their own device clocks (clock
        domains), crossing only through buffered bridges.

- [ ] **An `output_device` module: the ring as its own thing** (Matthew,
      2026-11-20: "the buffer could in fact be a separate module from the
      speaker out ... after it"). Design note:
      [docs/output-device-scope.md](docs/output-device-scope.md). One
      module per device owns `buffer_size`, `device_block`, the governor
      and the readout; speakers keep gain, pan and width. Fixes the
      last-wins governor and silent stream splits.
      **Decided 2026-11-20** (D1-D6, in the note): bind by name, with every
      channel the device honestly reports (2 if it can't say, 1 folds to
      mono); a second ring owner refused at design time; no device module
      = exactly today, the rule the rest answer to; buffered sinks kept as
      "legacy"; one module with a hold/bend actuator; the master stays out.
      Four slices, ready to build when Matthew says go.
- [ ] **Off-thread audio rendering + host-API selection** (both below
      under Later / wishlist, with their 2026-07-20 scoping). Matthew,
      2026-10-10: "my desktop system has gui lockups that mean unless
      rendering off thread it freezes the output". That's a stronger
      reason than the old "only if the readout shows underflows". For
      the session: what kind of lockup is it? A thread inside the same
      process still needs Python's GIL, so if the lockup is Python code
      holding it, a render thread starves too. It rides a lockup out only
      as far as its ring is deep, and a separate audio process is the
      full fix. If the lockup is native (window messages, the DPG frame),
      a render thread plus a deep ring may be enough. The stream-health
      reading under "Hands-on checks" is the first measurement to bring.
      *2026-10-12:* one suspect found and fixed on the way -- the
      scope's repaint held the GIL ~100 ms per trace per frame on a
      slow sweep (20e123a). See the hands-on check.
      *2026-11-19 planning session:* Matthew proposed pull scheduling (the
      output asks its upstream for N buffers, recursively) and possibly a
      C# rewrite, prompted by stereo drift in one of his patches. Findings:
      the engine is already block-based (one topologically sorted walk per
      block, numpy per module, no per-sample tick); a memoised pull from
      the sinks runs the same modules in an equivalent order, so it changes
      neither the sound nor the timing. The drift in that patch is the
      pitch_shifter pair (Audio I/O, Open defects). The part of the idea
      that does help, the output collecting buffers rendered ahead of time,
      is this item's render-ahead ring. Direction is Matthew's call.
      *Same day, the reading under load:* `DSP 15%`, `xrun 0`, `api MME`,
      no skipping (Hands-on checks, done). On that evidence neither the
      render-ahead ring nor a C# rewrite is needed for performance today;
      what is left for this item is the GUI-lockup freeze, if it still
      happens.
- [ ] **Subpatch containers** (L) — group modules into a reusable
      macro-module with exposed ports. Off the module menu 2026-10-10;
      Matthew: "can take or leave this, again a planning scope and plan
      if we take it". Spec one-liner in docs/MODULE_IDEAS.md § "The
      2026-08-04 brainstorm".

## Follow-ons and small items

*From the 2026-11-19 stereo work:*
- [x] **Buffered sink skipping with `auto_govern` on** (Matthew,
      2026-11-20, buffer_size 2048 / device_block auto: "it seems to do
      skip"; unticking it "made it more steady"). The governor chased the
      fill's device-block sawtooth. Fixed the same night: `fill` and
      `auto_govern` read the fill averaged over one device period.
      **HANDS + EARS:** same patch, `auto_govern` back on -- steady now?
- [x] **`buffers` slider on the buffered sinks** (Matthew, 2026-11-21:
      "offer up the number of buffers as a slider"). 2..32, default 8 (the
      old fixed count); cushion and latency = buffers / 2 x buffer_size.
      **HANDS + EARS:** try 4 for tighter singing, 16 for a busy machine.
- [x] **The speaker device list hid which host API each entry was**
      (Matthew's device tour, 2026-11-21: one name shared by MME,
      DirectSound and WASAPI could not open; WDM-KS entries failed; only
      DirectSound behaved, and he could not choose it for Speakers 2).
      Fixed: one entry per host API, labelled `DirectSound: ...`, opened
      exactly; WDM-KS left out; old bare names resolve (ambiguous ->
      DirectSound first). **HANDS + EARS:** pick `DirectSound: Speakers 2
      ...` -- does it play clean where MME stuttered?
- [x] **A live device_block change left the old stream looping forever**
      (Matthew, 2026-11-21, 512 -> 1024 on an MME device: it "kept
      repeating the last buffer", and after Stop / Start the old stream
      still played alongside the new). `close()` swallowed a failed `stop()`
      and skipped `close()`, orphaning the stream. Fixed: stop, else abort,
      then close regardless, failures said in the status bar, an unclosable
      stream kept and retried at Stop; a rebuild on the same device closes
      the old stream before the new one opens.
      **HANDS + EARS:** the same live change again -- clean switch, no loop?
- [x] **A buffered sink's cushion is only one device block unless governed**
      (found 2026-11-21 from Matthew's screenshot: buffer_size 8192,
      device_block 2048, auto_govern off -> `2048/65536`). The ring starts
      empty and the device starts pulling at once, so ungoverned it never
      holds more than one bite: buffer_size is a ceiling, not a cushion.
      Same root as the item below; one fix covers both (prime the ring).
      **Fixed 2026-11-21** with the item below: buffered streams open half
      full of silence. **HANDS + EARS:** 8192 / 2048, governor off -- the
      readout near 50%, no stutter from underruns?
- [x] **Governed sinks stretch hard for the first seconds after Start**
      (found 2026-11-20 chasing the skip). The ring starts nearly empty, so
      the governor pushes the ratio to ~1.19 until it reaches half: at
      buffer 4096 / device_block 512 (a 32768 ring) the first ~8 s splice
      audibly. Fix offered: start a governed stream's ring half full of
      silence, at the setpoint, so the governor begins at 1.0 (Start then
      has the half-ring latency it would settle at anyway).
- [x] **The device stream's own underflows are invisible** (found
      2026-11-20). `_DeviceOutput._callback` ignores PortAudio's status, so
      a late callback on the second device (an MME glitch, GIL contention)
      never shows: `under` counts only our ring running dry. Count
      `output_underflow` there and show it on the node as `late N`.
      **Done 2026-11-21:** `late N` on the readout's first line, amber on a
      tick. **HANDS:** on the stuttering MME entry -- does `late` climb?
- [ ] **Stereo: which other modules pull left and right apart** --
      SCOPED 2026-11-19, `docs/stereo-scope.md` (Matthew asked). Four
      causes: deciding timing from its own audio, its own random stream,
      its own clock, or level from its own audio (dynamics). Recommended
      order: (1) **disk_writer `in_r`** -> one stereo WAV through one
      queue, so a dropped block drops both sides (two mono writers can part
      by a block under load and never rejoin; he records L/R pairs); (2)
      **linked dynamics** -- limiter, transient_shaper, compressor,
      noise_gate with `in_r` and one detector for both sides (one
      session); (3) chorus / flanger / phaser true-stereo input sharing one
      LFO, then octaver, bitcrusher (jitter), freq_shifter / ring_mod
      (carrier). Mono-in effects (reverb, convolver, delay, freeze,
      granular, resampler) don't drift but sum a stereo source; take them
      as patches ask. Filters/EQs/curves/VCA: convenience jacks only
      (motion_eq / sweep_eq / tilt_eq as before). Leave rotary mono. Also
      found: the tape's three seeds overlap across module ids (#4's drift
      = #3's flutter stream). Waits on Matthew's pick.
      **Item 1 BUILT 2026-11-19:** disk_writer `in_r` -- one two-channel
      WAV through one queue; a drop loses both sides of a block or
      neither; the node shows `rec: mono/stereo, dropped N` (green clean,
      red once lost); `mic_karaoke_recorder.json` now records stereo.
      Next on the list: the linked dynamics.

*From the seventh batch (2026-10-12):*
- [ ] **Sink open ladder runs on every reconcile** while a device is
      broken (up to 7 attempts per graph edit while running): could
      stutter the GUI. Retry only when that sink's device or
      buffer_size changes, or on Start.
- [ ] **More state that resets on a block-size change:** `tape`
      (the whole tape incl. the stop transport and its RNGs; also on
      unpatching `stop` / raising `stop_time`; the ring length is
      pinned in a tape test), `bowed` / `wind` (string/bore cleared),
      `granular` (grains in flight dropped), `convolver` (tail lost).
      `_ring_regrow` is the pattern. Tape is the strongest candidate.
- [ ] **`autopan` `rate_cv` is still a block average** — the shared
      `_mod_rate_cv_phase` applies.
- [ ] **`ring_mod`'s internal carrier re-wraps its phase per block**
      (`_render_ring_mod`, colour.py) — `_osc_carried_phase` fixes it.
- [ ] **LFO period grid:** `k * rate/sr` is block-size exact but not
      always ON the grid at whole-sample periods; the clock's integer
      form would put it there. Minor.
- [ ] **pluck's silence gate is per block**, so at block 64 a block
      shorter than a pitch period can cut the tail early (~-92 dBFS,
      inaudible). Judge silence over >= one period, or by energy.
- [ ] **MODULES.md: 10 `_To document._` stubs** — keyboard,
      cv_to_frequency, vca, cv_to_audio, schmitt, combiner,
      cv_combiner, speaker_output, left/right_speaker_output. And the
      `sequencer` `reverse` note still calls same-sample edges "a race
      between two float phases" (deterministic since the clock fix).
      A docs agent's job.
- [ ] **`render_audit` could verify each file it writes** (one corrupt
      .npz seen once under eight agents' memory pressure).

- [ ] **`autopan` follow-ons:** smooth-random shape, a clocked phase
      offset, a separate tremolo rate, `width` for a stereo pair, a
      `pan_cv` depth knob.
- [ ] **Loader follow-on:** the editor could OFFER TO REPAIR a dropped
      cable (nearest-name port match) rather than only naming it.
- [ ] **`cv_recorder`: save the loop in the patch** — today it lives in
      backend state and is lost on Stop, the honest gap for a
      *performance* capture. *Hoisted 2026-10-10 from the archived
      `cv_recorder` entries (2026-09-19 / 09-20), where it was the one
      follow-on still open.*

*Code health:*
- [ ] **Split `ui/app.py`** (7.4k lines, one `App` class) -- the custom
      panels (possibility, selector, sampler face, scope) first.
- [ ] **Optional: the module-level DSP kernels** (`_Oversampler4`,
      `_GrainShifter`, the drum hits, ...) could move to their own
      `audio/dsp/` module, but tests import them from `numpy_backend` by
      name, so that needs a re-export shim. *Hoisted 2026-10-10 from the
      finished backend-split plan (archived), where it was the one thing
      left.*

## Build queue — the keep-list and the ideas backlog

- [ ] **The 2026-08-04 brainstorm keep-list** — Matthew: "Can you add
      to the todo" (2026-08-04, with the full writeup pasted back).
      Twelve items, one-liners now living in docs/MODULE_IDEAS.md
      § "The 2026-08-04 brainstorm" — promote to a full spec when
      picked, the usual workflow. The menu:
      * Sources: ~~`bowed`/`wind`~~ (BOTH SHIPPED 2026-09-18, #94/#95 —
        see § "The physical-modeling family, sustained").
      * Modulation: `function_generator` — **SHIPPED 2026-08-23**, see
        § "The function generator" below,
        ~~`drift`~~ (SHIPPED 2026-09-19, #96 — see § "The keep-list,
        continued"), ~~`cv_math`~~ (SHIPPED 2026-09-19, #97, same §),
        `cv_recorder` (M — the modulation looper; nothing else
        captures performance).
      * Effects: ~~`rotary`~~ (SHIPPED 2026-09-14, module #91 — see below),
        `vowel` (S–M — formant filter bank, A–E–I–O–U morph),
        `freeze` (M — spectral freeze pad), ~~`autopan`~~ (SHIPPED
        2026-09-24, module #101 — see § "Nine follow-ons in parallel").
      * I/O: `midi_output` (M — gates/CV → notes/CCs; the rack as
        the brain of a hardware rig).
      * Endgame (architecture): **subpatch containers** (L — patches
        become modules; makes "running out" structurally impossible)
        and **snapshot morph** (M–L — knob scenes interpolated by
        one CV).
      *Status 2026-10-10: `cv_recorder` (#98), `vowel` (#99) and `freeze`
      (#100) have shipped as well, so what is left on this list is
      `midi_output`, subpatch containers and snapshot morph. The §
      references above now point into TODO-ARCHIVE.md.*
      *Matthew, 2026-10-10:* `midi_output` is wanted, "but only for midi
      based patches" (the hardware-rig case). Subpatch containers moved
      to § "Plan together first", snapshot morph to Later / wishlist.
      Neither is easy, and both are off the module menu.
- [ ] **Module ideas backlog** — see [docs/MODULE_IDEAS.md](docs/MODULE_IDEAS.md)
      (written 2026-07-04; realigned 2026-10-10, open items first). Open
      and spec'd: `pitch_detector` (M–L), `spectrum` (M). One-liners, spec
      when picked: the keep-list's three above, plus the quick hits
      `exciter`, `gate_delay`, `sequential_switch`, `macro`, `tuner`
      (needs `pitch_detector`), `looper` (L). The 47 shipped specs are in
      the doc's appendix. Pick items into this list as they're chosen.

## Later / wishlist

- [ ] **Switch audio backend live, from the GUI** (Matthew, 2026-11-20:
      "if we could offer this dynamically and reinit the audio subsystem
      i'd like it more but like this might be a multi step process").
      A menu entry listing the available backends; picking one stops the
      transport, tears the old backend down, builds the new one, compiles
      the current patch into it and restarts if it was running. Multi-step:
      the App holds `self.backend` in many places (meters, readouts, device
      pickers, the sink rings), and pyo's server is process-global. Scope
      before building. Today: `--backend` / `PYSYNTHRACK_BACKEND`.

- [ ] **Off-thread audio rendering (render thread + ring buffer)** — SCOPED
      2026-07-20, gated on the readout above. *2026-10-10: wanted, and
      for a planning session with Matthew first; see § "Plan together
      first".* `_fill_output` currently renders
      the whole graph inside the PortAudio callback, so there is zero slack for
      a scheduling spike. Move `render_block_multi` onto a dedicated thread
      feeding a sample-counted ring; the callback becomes a memcpy.
      `_DeviceOutput` is already exactly this pattern (ring + thin callback +
      underrun/drop telemetry + live on-node readout) — same shape, producer
      and consumer swapped. Queue depth as a toolbar slider beside the buffer
      size; **depth is added latency**, so the two trade against each other and
      async lets you go *smaller* on the device block and spend the budget on
      depth instead, which is the better deal. Companions: raise thread
      priority (`AvSetMmThreadCharacteristicsW("Pro Audio")` +
      `SetThreadPriority` via ctypes — without it the render lands on an
      *unboosted* thread and could regress), and `sys.setswitchinterval(0.001)`
      so per-sample loops can't hold the GIL for 5 ms. Only worth building if
      the readout shows underflows **without** overloads. Moderate/medium-risk:
      touches the duplex mic path (`_input_block` is read synchronously inside
      the callback today) and every `_device_outputs` push.
- [ ] **Host-API / device selection for the main stream** — cheap follow-up.
      The main stream opens with no `device`, `latency` or host-API hint, so
      PortAudio takes the system default (typically MME on Windows). Offer a
      host-API picker (WASAPI, optionally `sd.WasapiSettings(exclusive=True)`)
      and a `latency` hint. Possibly a bigger win than the render rewrite for a
      fraction of the work — the new `api` readout says whether it's worth it.
- [ ] **Snapshot morph** (M–L) — save knob scenes, interpolate between
      them with one CV. Off the module menu 2026-10-10 (Matthew: "nah,
      unless easy to implement", and it isn't): a morph CV drives every
      numeric param of every module each block, through the single
      param-write door (`App._set_module_param`, tripwired). Combos and
      bools would snap at the midpoint. Kept here so the idea survives.

## Standing notes (not tasks)

Gotchas worth keeping in view while working here, not work to do.

- [ ] Gotcha for tests: `test_voice_collapse`'s tripwire reads the backend
      with `inspect.getsource`, so editing `numpy_backend.py` DURING a run
      fails it spuriously (line numbers shift). Not a bug; don't chase it.
- [ ] **Recipe note:** agent worktrees branch from the last PUSHED
      commit, not main's HEAD — push before a batch, or expect the
      agents' suite counts to run low and an import-line conflict.
