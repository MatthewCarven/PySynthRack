# PySynthRack — functional spec

What every part of the synth **does**, written so it can be rebuilt in another
language (C# or C++). It deliberately leaves out **how** the Python does it:
no algorithms, no buffer layouts, no library calls. Where matching the sound
exactly needs the original technique, a module file names it in one line and
points at the reference implementation.

Snapshot of `main` at `486bbe9` (2026-11-26): 102 module types, 734
parameters, 475 ports.

## How to read it

1. [engine-and-conventions.md](engine-and-conventions.md): the contract every
   module file assumes. It covers the patch model and file format, signal
   kinds and value ranges, pitch CV, gates, voices and polyphony, cabling
   rules, engine timing, and the house invariants.
2. [app-shell.md](app-shell.md): the application around the rack. It covers
   the node editor, menus and toolbar, keyboard and mouse, settings, the
   command line and error reporting.
3. `modules/<type>.md`: one file per module type, indexed below.
4. [FINDINGS.md](FINDINGS.md): what the extraction turned up in the
   reference: 146 issues, among them bugs a rebuild should not copy,
   conventions the modules disagree on (decide them once), docs that have
   drifted, and notes a porter needs. The module files describe the code as
   it behaves, bugs included, so read this alongside them.
5. [rebuild-decisions.md](rebuild-decisions.md): deliberate departures from
   the reference for the rebuild, decided as we go. Where an entry
   changes something, it wins over the rest of the spec.

Every module file has the same layout:

| Section | Holds |
|---|---|
| Title + `>` line | The type key as saved in patches, a display name, a one-line summary |
| Property box | Category, reference class/renderer, polyphony, channels, latency, external resources |
| What it does | Purpose and typical use |
| Inputs / Outputs | Every port: kind, what it carries, range and units, what happens when it is unpatched |
| Parameters | Every parameter: exact key, type, default (as a JSON literal), range or options, unit, effect |
| Behaviour | Modes, trigger and gate semantics, timing, clamps, voice and stereo handling, exact neutral settings |
| Node UI | Anything on the node beyond one control per parameter (buttons, readouts, panels, pickers) |
| Persistence | What a saved patch holds, and what is runtime-only |
| Reconstruction notes | Invariants the tests pin, the technique family in one line, known quirks |

One caveat applies everywhere. Runtime state that a file calls *not saved*
can still carry over when you open another patch that has a module of the
same id and type (engine §6.4). That is a reference bug, FINDINGS 2.1, not a
contract.

Port names, parameter keys and defaults are taken from the code, and
`tools/spec_check.py` holds every file to them. A rebuild that keeps them can
load the existing `examples/*.json` patches unchanged.

## Keeping it current

The spec describes the rack, so it changes when the rack does:

```
python tools/spec_check.py check            # every file still matches the registry?
python tools/spec_check.py skeleton <type>  # starting file for a new module
python tools/spec_check.py index            # rebuild the index below from the summaries
```

`check` catches a renamed key, a changed default, a new or removed port, a
missing file or a gap left unfilled. It cannot catch a behaviour change, so
when a module's behaviour changes, update its file in the same commit.
`docs/MODULES.md` remains the detailed reference, history and rationale
included. This spec is the distilled contract.

`extraction/` keeps the raw notes behind FINDINGS.md: each writer's flags and
the three reviews, with how each problem was reproduced.

## Module index

<!-- module-index:start -->

### Sources (23)

| Module | What it's for |
|---|---|
| [`bowed`](modules/bowed.md) | Bowed-string physical model: the note sustains while the gate is held, with bow pressure and bow speed as playable controls. |
| [`cv_gates`](modules/cv_gates.md) | Seventeen per-key enveloped CV outputs (C4…E5) from the computer keys, all sharing one ADSR setting. |
| [`cv_keyboard`](modules/cv_keyboard.md) | Computer keys as a 16-voice 1 V/oct pitch-and-gate controller, plus twelve per-pitch-class gate jacks. |
| [`cv_to_frequency`](modules/cv_to_frequency.md) | CV-controlled oscillator whose pitch follows its own three-point CV→Hz curve, log or linear, with an optional separate curve for negative CV. |
| [`file_player`](modules/file_player.md) | Streams an audio file (or a video's audio track) into the patch as stereo, with transport, seek bar and a play queue. |
| [`fm_op`](modules/fm_op.md) | One DX-style phase-modulation operator: a sine whose phase is pushed by an audio input, with ratio, index and self-feedback. |
| [`hat_drum`](modules/hat_drum.md) | Hi-hat from six detuned square waves high-passed near 7 kHz; closed and open triggers share one voice, closed chokes open. |
| [`key_cv`](modules/key_cv.md) | Binds one computer key to a CV that moves (optionally gliding) between two chosen values; chainable via `in`. |
| [`key_trigger`](modules/key_trigger.md) | Binds one computer key (via Learn) to a gate, a 5 ms trigger pulse, or a press-to-toggle latch. |
| [`keyboard`](modules/keyboard.md) | Computer keys play a built-in 16-voice tone; outputs per-voice audio and per-voice gates. |
| [`kick_drum`](modules/kick_drum.md) | Pitch-envelope kick: a sine diving from `freq_start` to `freq_end`, with click transient, drive, velocity and 1 V/oct tuning. |
| [`mic_input`](modules/mic_input.md) | A live audio input device (microphone, interface) as a stereo audio source. |
| [`midi_input`](modules/midi_input.md) | A hardware MIDI controller as a 16-voice note source: built-in tone, per-voice gate and velocity, wheel/pressure CVs. |
| [`modal`](modules/modal.md) | Bank of tuned resonators (bar, bell, membrane, string) rung by any audio on `excite`; 1 V/oct pitch, stereo mode spread. |
| [`noise`](modules/noise.md) | White, pink, brown or violet noise, RMS-matched, optionally seeded for repeatable streams; the same signal on an audio and a CV jack. |
| [`organ`](modules/organ.md) | Nine-drawbar additive tonewheel organ voice: gate-articulated sine partials, key click, single-trigger percussion and the scanner vibrato/chorus. |
| [`oscillator`](modules/oscillator.md) | Periodic tone generator: sine, saw, square/pulse, triangle in naive, PolyBLEP and wavetable flavours, with 1 V/oct FM, AM and PWM. |
| [`pluck`](modules/pluck.md) | Extended Karplus–Strong plucked string: each trigger plucks a tuned, decaying string, one string per voice slot. |
| [`sampler`](modules/sampler.md) | Pitched, gate-triggered playback of one audio file: per-voice playheads, one-shot / gated / looped, with region and slice control. |
| [`snare_drum`](modules/snare_drum.md) | Snare: two decaying head modes (~185 / 330 Hz) under band-passed wire noise, balanced by `snappy`. |
| [`supersaw`](modules/supersaw.md) | Seven detuned band-limited saws per voice on the asymmetric JP-8000 detune table, with blend and equal-power stereo spread. |
| [`wavetable_morph`](modules/wavetable_morph.md) | Scanning wavetable oscillator: `position` crossfades through a stack of band-limited single-cycle frames (built-in or one imported WAV). |
| [`wind`](modules/wind.md) | Blown-pipe physical model (flute jet or clarinet reed): the note sounds while the gate is held, breath playable per sample. |

### Filters & EQ (8)

| Module | What it's for |
|---|---|
| [`crossover`](modules/crossover.md) | Two-way Linkwitz-Riley (LR4) band splitter: `low` and `high` outputs that sum back flat, corner sweepable by CV. |
| [`filter`](modules/filter.md) | Resonant 2-pole lowpass / highpass / bandpass filter with CV-swept cutoff and resonance. |
| [`loudness`](modules/loudness.md) | Equal-loudness contour: bass and treble shelves that bloom as `level` drops, plus manual bass/treble trims. |
| [`motion_eq`](modules/motion_eq.md) | Four peaking bands like `parametric_eq`, each with CV inputs for its centre (1 V/oct), gain (dB) and Q (doublings). |
| [`parametric_eq`](modules/parametric_eq.md) | Four peaking (bell) bands in series, each with its own centre, gain and Q; mono, or a stereo pair on one set of knobs. |
| [`sweep_eq`](modules/sweep_eq.md) | One resonant CV-swept band (band-pass wah, resonant low-pass, or a peaking bell) with dry/wet mix. |
| [`tilt_eq`](modules/tilt_eq.md) | One-knob spectral seesaw about a pivot: lows up and highs down by the same dB (or the reverse), CV-controllable. |
| [`vowel`](modules/vowel.md) | Formant filter: five parallel resonances shaped like a sung A/E/I/O/U, morphable by knob or CV, with a throat-size shift. |

### Effects (24)

| Module | What it's for |
|---|---|
| [`bitcrusher`](modules/bitcrusher.md) | Lo-fi digital degradation: mid-tread bit-depth quantizer plus aliased sample-and-hold decimation, with jitter, DC filter and dry/wet mix. |
| [`chorus`](modules/chorus.md) | Detuned stereo chorus: 1–6 copies on LFO-swept short delays, panned across L/R; mono in, no feedback. |
| [`compressor`](modules/compressor.md) | Feed-forward soft-knee compressor: peak/RMS detector, external sidechain, threshold CV, make-up, parallel mix and a gain-reduction CV out. |
| [`convolver`](modules/convolver.md) | Convolution reverb / cabinet: convolves the input with an impulse-response file; a stereo IR gives a stereo pair. |
| [`delay`](modules/delay.md) | Analog-voiced feedback echo: darkening repeats, time CV, freeze hold, clock sync with feel, and ping-pong stereo. |
| [`distortion`](modules/distortion.md) | Oversampled drive stage — soft (tanh), hard (clip) or tube (asymmetric tanh) — with post tone low-pass, level and dry/wet mix. |
| [`flanger`](modules/flanger.md) | Swept resonant comb (short LFO-swept delay with bipolar feedback), stereo, with through-zero mode, clock sync and a manual jack. |
| [`freeze`](modules/freeze.md) | Spectral freeze: a gate edge captures the input's spectrum and holds it as a seamless, stationary pad; the dry passes alongside. |
| [`freq_shifter`](modules/freq_shifter.md) | Bode single-sideband frequency shifter: adds a fixed Hz offset to every partial, both sidebands out, with linear-Hz CV and feedback. |
| [`granular`](modules/granular.md) | Grain cloud over a live-recorded history buffer: grain delay, granular pitch shift, scatter sprays, freeze and scrub. |
| [`limiter`](modules/limiter.md) | Brickwall lookahead peak limiter: the output never exceeds `ceiling`; fixed latency equal to the lookahead. |
| [`noise_gate`](modules/noise_gate.md) | Downward gate with Schmitt hysteresis, hold timer, attack/release ramps, a range floor, external sidechain and a 0/1 `open` output. |
| [`octaver`](modules/octaver.md) | Analog-style sub-octave generator: zero-crossing flip-flops make −1 and −2 octave squares, envelope-ridden and low-passed under the dry. |
| [`phaser`](modules/phaser.md) | Swept allpass-notch phaser (4/6/8 stages, bipolar feedback), stereo, with clock sync and a manual jack. |
| [`pitch_shifter`](modules/pitch_shifter.md) | Time-preserving granular pitch shifter with formant preservation, shimmer feedback, a harmony voice and a stereo mode. |
| [`resampler`](modules/resampler.md) | Varispeed (tape-style) pitch shifter: pitch and speed move together; looping buffer, glide, stereo detune, tape-stop brake. |
| [`reverb`](modules/reverb.md) | Stereo feedback-delay-network reverb: mono in, decorrelated L/R tail, decay/damping/mix CV and a lossless freeze. |
| [`ring_mod`](modules/ring_mod.md) | Ring modulator: multiplies the input by an external audio carrier or an internal 1 V/oct-swept sine, with dry/wet mix. |
| [`rotary`](modules/rotary.md) | Leslie cabinet: crossover into a spinning horn and a counter-rotating drum, heard as tremolo + Doppler by two virtual mics. |
| [`tape`](modules/tape.md) | Analog tape character in one pass — wow, flutter, drift, saturation, hiss, head bump — plus a tape-stop gate. |
| [`transient_shaper`](modules/transient_shaper.md) | Threshold-free attack/sustain shaper: boosts or cuts onsets and tails independently of level, from a fast/slow follower pair. |
| [`vinyl`](modules/vinyl.md) | Record-surface simulator: seeded dust crackle, 40 Hz bearing rumble and 0.55 Hz (33⅓ rpm) pitch wobble; a noise bed when unpatched. |
| [`vocoder`](modules/vocoder.md) | Channel vocoder: the modulator's band envelopes gate the carrier's matching bands, plus a noise path for sibilants. |
| [`waveshaper`](modules/waveshaper.md) | Oversampled wavefolder: triangle (hard reflection) or sine fold, with pre-fold symmetry offset, CV-swept fold depth and dry/wet mix. |

### Modulation (18)

| Module | What it's for |
|---|---|
| [`ad_envelope`](modules/ad_envelope.md) | Fire-and-forget linear attack/decay envelope for percussion: a trigger plays the whole shape, whatever the gate length. |
| [`adsr`](modules/adsr.md) | Gate-driven linear attack/decay/sustain/release envelope, with a velocity input latched at each note's start. |
| [`arpeggiator`](modules/arpeggiator.md) | Collapses held polyphonic notes into a clocked mono 1 V/oct line — five orders, octave passes, latch, optional internal clock. |
| [`bernoulli_gate`](modules/bernoulli_gate.md) | Probability switch: each incoming gate goes whole to `out_a` or `out_b` by a seeded coin flip, independent or toggling. |
| [`burst`](modules/burst.md) | Ratchet generator: each trigger fires `count` gates, free-running with an accelerando/ritardando warp or on clock edges, plus a decaying per-gate CV. |
| [`chaos`](modules/chaos.md) | Strange-attractor CV source (Lorenz or Rössler): three coherent, never-repeating, fully deterministic CVs plus a rhythm gate. |
| [`clock`](modules/clock.md) | Tempo-driven gate pulse train with swing, a run/hold and reset transport, and CV-modulated tempo. |
| [`clock_divider`](modules/clock_divider.md) | One clock in, five gates out: ÷2, ÷4, ÷8, a custom ÷n with swing and a ×m multiplier, sharing a downbeat after `reset`. |
| [`drift`](modules/drift.md) | Smooth wandering random CV: seeded random targets at a set rate (or on clock edges), joined by half-cosine glides. |
| [`euclidean`](modules/euclidean.md) | Euclidean rhythm gate: spreads `fills` hits evenly over a `steps`-tick loop, with rotation, an accent layer and CV on the fill count. |
| [`fader_seq`](modules/fader_seq.md) | The `sequencer` engine behind a hardware-style panel: sixteen vertical pitch faders, each with an on/off tick. |
| [`function_generator`](modules/function_generator.md) | West-coast rise/fall function: envelope, LFO, clock or gate delay, with curve shaping, rate CVs and end-of-rise/end-of-cycle pulses. |
| [`lfo`](modules/lfo.md) | Low-frequency CV oscillator (sine, triangle, square, saw, seeded stepped random) with a rate CV and a sample-accurate phase reset. |
| [`logic`](modules/logic.md) | Two-input gate algebra with all outputs live at once: AND, OR, XOR, NAND and NOT A. |
| [`possibility_selector`](modules/possibility_selector.md) | Clocked 1-to-4 gate router: each step sends the gate to one output, rests, or picks among a subset by seeded weighted chance. |
| [`possibility_seq`](modules/possibility_seq.md) | Clocked 16-step gate sequencer whose steps are rest, hit or undecided (`?`), resolved by seeded chance per take. |
| [`sequencer`](modules/sequencer.md) | Clock-driven 16-step pitch + gate sequencer with rests, four run directions, a live reverse gate and seeded random order. |
| [`shift_random`](modules/shift_random.md) | Looping 16-bit shift-register random CV (Turing-machine style): locked loop, slow mutation or random, all seeded. |

### Routing & VCA (7)

| Module | What it's for |
|---|---|
| [`autopan`](modules/autopan.md) | Panner with its own LFO: places a mono source or balances a stereo pair; free-running or clock-synced; tremolo blend. |
| [`combiner`](modules/combiner.md) | Bare four-input audio summer at unity gain, with no controls: a structural join for parallel paths. |
| [`cv_combiner`](modules/cv_combiner.md) | Sums or averages up to four CV signals into one, so several modulators can drive one destination. |
| [`matrix_mixer`](modules/matrix_mixer.md) | 4×4 bipolar gain matrix with a per-column CV and an optional soft ceiling: the guarded door for feedback patching. |
| [`mid_side`](modules/mid_side.md) | M/S encoder and decoder with a stereo-width control and a "bass mono" highpass on the side signal; all four views are live at once. |
| [`mixer`](modules/mixer.md) | Four-channel mono audio mixer: per-channel gain trims, per-channel VCA-style gain CVs, and a master gain. |
| [`vca`](modules/vca.md) | Voltage-controlled amplifier: audio × CV × gain, sample by sample. The stage that makes an envelope audible. |

### CV & Utilities (14)

| Module | What it's for |
|---|---|
| [`audio_to_cv`](modules/audio_to_cv.md) | Envelope follower: rectifies audio and smooths it, with separate attack and release, into a CV that tracks loudness. |
| [`chord`](modules/chord.md) | Turns a mono pitch + gate into a four-voice chord on four voice slots: presets, custom intervals, strum, spread, inversion, re-trigger. |
| [`constant`](modules/constant.md) | A fixed CV level dialled by hand: a patchable DC source with no inputs. |
| [`cv_math`](modules/cv_math.md) | Two-input CV algebra with all seven functions live at once: min, max, average, difference, product, rectify, invert. |
| [`cv_offset`](modules/cv_offset.md) | Adds a fixed DC level to a CV, re-centring a modulator. Unpatched, it emits the offset as a constant. |
| [`cv_recorder`](modules/cv_recorder.md) | Fixed-length CV looper: record a CV or knob gesture (replace/overdub) and loop it, with play/stop, reverse, speeds, one-shot and clock sync. |
| [`cv_scale`](modules/cv_scale.md) | Attenuverter: multiplies a CV by a fixed factor, to attenuate, amplify or invert it. |
| [`cv_to_audio`](modules/cv_to_audio.md) | Signal-kind bridge: relabels a CV as audio, with an optional gain. The samples are otherwise unchanged. |
| [`meter`](modules/meter.md) | Inline level meter: passes audio through untouched and shows peak, RMS or LUFS-style level per channel. |
| [`quantizer`](modules/quantizer.md) | Snaps a 1 V/oct pitch CV to the nearest note of a scale, continuously with hysteresis or on gate edges, with a note-changed trigger. |
| [`sample_hold`](modules/sample_hold.md) | Sample-and-hold or track-and-hold for CV, with a seeded per-edge probability (CV-modulatable) and an optional output glide. |
| [`schmitt`](modules/schmitt.md) | CV-to-gate Schmitt trigger: two thresholds with hysteresis turn a wobbly CV into a clean gate. |
| [`scope`](modules/scope.md) | Inline oscilloscope: bit-exact pass-through plus a triggered single, dual or XY waveform display with optional afterglow. |
| [`slew`](modules/slew.md) | Slew limiter / lag for CV: separate rise and fall times, linear or exponential, with rate CVs and clock-relative times. |

### Outputs (8)

| Module | What it's for |
|---|---|
| [`buffered_specific_speaker_output`](modules/buffered_specific_speaker_output.md) | Device-pinned stereo sink with its own output block size and cushion, a live ring readout, and a ring governor. |
| [`disk_writer`](modules/disk_writer.md) | Records its input to a 16-bit WAV file: mono, or one two-channel file when `in_r` is patched. |
| [`left_speaker_output`](modules/left_speaker_output.md) | Mono sink hard-panned left: plays its input, scaled by `gain`, on the left channel only. |
| [`right_speaker_output`](modules/right_speaker_output.md) | Mono sink hard-panned right: plays its input, scaled by `gain`, on the right channel only. |
| [`speaker_output`](modules/speaker_output.md) | Mono sink: plays its input, scaled by `gain`, at full level on both channels of the main output. |
| [`specific_stereo_speaker_output`](modules/specific_stereo_speaker_output.md) | A `stereo_speaker_output` that can be pinned to a chosen playback device instead of the main output. |
| [`stereo_speaker_output`](modules/stereo_speaker_output.md) | Stereo master-bus sink: equal-power pan for a mono source; balance and mid/side width for a stereo pair. |
| [`warping_buffered_speaker_output`](modules/warping_buffered_speaker_output.md) | The buffered device sink whose ring governor bends pitch on purpose: a starving ring becomes tape-style wow. |
<!-- module-index:end -->
