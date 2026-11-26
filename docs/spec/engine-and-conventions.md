# Engine & conventions
> What every module file assumes and does not repeat: the patch model and file format, signal conventions, cabling, polyphony, engine timing and output, backends, and the house invariants.

Reference behaviour is the backend named `numpy` at HEAD 486bbe9 (§7). Where docs and code disagreed, this chapter follows the code; the disagreements are in `extraction/flags/C0a-engine.md`.

| Term | Meaning |
|---|---|
| fs | Engine sample rate (44100 Hz in the app, §6.1). |
| block | The samples one pass of the graph renders; *block size* = frames per block. |
| mono buffer | One lane of samples for one block. |
| voice buffer | V lanes ("rows", "voice slots"), 1 ≤ V ≤ 16, each one block long. Row index = slot number. |
| CV unit | 1.0 on a `cv` signal ("1 V" in modular speak). |
| unpatched | No cable feeds the input, **or** the cable's source produced nothing on that port this block. Each module file says what unpatched means for its inputs. |

## 1. Patch model

### 1.1 Modules
| Field | Type | Meaning |
|---|---|---|
| `type` | string | One of the 102 registered type strings (the module files' names). Fixes ports, parameter keys/defaults and behaviour. |
| `id` | int ≥ 1 | Unique in the patch, stable for the module's life. Keys cables, saved node positions and runtime state (§6.4). |
| `name` | string | Display label only; defaults to `type`. Node title is `name (#id)`. Not editable in the editor (file only). |
| `params` | object | Exactly the type's parameter keys (see its module file). Values are JSON scalars except `file_player.playlist` (array of strings) and `midi_input.velocity_curve` (object). A key not given takes its default. |

- A module type declares: parameter keys with defaults, input ports, output ports, and an Add-menu category. Categories, in menu order: Sources, Filters & EQ, Effects, Modulation, Routing & VCA, CV & Utilities, Outputs; types sorted by name inside each.

### 1.2 Ports
- A port is (name, direction `in`/`out`, kind `audio`/`cv`/`gate`), fixed per type; ports never appear or vanish with parameter values.
- Names are unique per direction. An input and an output may share a name (`arpeggiator`, `chord`: `pitch_cv` and `gate` both ways), so a port is identified by (module id, direction, name).
- Ports hold no state; connections live only in the cable list.

### 1.3 Ids
- A new module takes the patch's next-id counter, which then increments. A new, empty patch starts at 1.
- Ids are never reused within a patch: deleting a module does not lower the counter.
- Saved as `next_id`; on load the counter = max(`next_id`, highest module id + 1).

### 1.4 Cables
- A cable is (source module id, source **output** port, destination module id, destination **input** port). Directed; no gain, no parameters.
- Cable-list order is meaningful: it decides which cable of a feedback loop reads late (§4.3) and which of two cables on one input is used (§4.2). New cables append; saving keeps the order; deleting and re-drawing a cable moves it to the end.
- Deleting a module deletes every cable touching it.

### 1.5 Cable validity
| Rule | Editor (drawing a cable) | Loader (reading a file) |
|---|---|---|
| Both modules exist | refused | cable dropped + warning |
| Source port is an output of the source, destination port an input of the destination | refused (cables can only be dragged out → in) | dropped + warning; says "the cable is backwards" when the names exist the other way round |
| Kinds equal | refused | dropped + warning |
| Destination input not already fed | refused: "… already has an incoming cable … Disconnect it first." | **not checked**: both cables kept, no warning |
| Entry has all four fields with integer-convertible ids | — | dropped + "unreadable entry" warning |

Not rules: self-patching, cycles and fan-out are all legal.

## 2. Patch file format
One UTF-8 JSON object (written with 2-space indent):

| Key | Type | Required | Meaning |
|---|---|---|---|
| `version` | int | no | Always written as `1`; never read. There is no other versioning (only the aliases below). |
| `next_id` | int | no | Next-id counter (§1.3); missing → derived from the ids. |
| `modules` | array | no (`[]`) | Module objects. Array order = module order (render tie-break, sink summing order). |
| `cables` | array | no (`[]`) | Cable objects. Order is meaningful (§1.4). |
| `ui` | object | no | Editor metadata. Written only when non-empty; unknown keys are kept on round-trip. |

| Module key | Type | Required | Notes |
|---|---|---|---|
| `id` | int | yes | Must be a JSON integer. |
| `type` | string | yes | Registered type string. |
| `name` | string | no | Missing or `null` → `type`. |
| `params` | object | no | Missing → all defaults; partial → the rest default. |

Cable object: `src_module_id` (int), `src_port` (string), `dst_module_id` (int), `dst_port` (string) — all required (ids written as numeric strings are accepted).

| `ui` key | Shape | Meaning |
|---|---|---|
| `node_positions` | object: `"<id>"` → `[x, y]` | Node position in canvas units at 100 % zoom (divided by the zoom on save). A module with no entry is auto-placed. |
| `zoom` | number | Editor scale factor; re-applied on load, clamped 0.25…3.0. |
| `window` | `{"width", "height", "x", "y"}` | Window size/position, integers (`x`/`y` may be `null`). On load: size ≥ 320×240 and ≤ the desktop; position clamped into the desktop, or left alone when desktop bounds are unknown. |

The editor writes `zoom` and `window` on every save, and `node_positions` whenever the patch has modules. Worked example (an LFO sweeping a filtered saw):

```json
{
  "version": 1,
  "next_id": 5,
  "modules": [
    {"id": 1, "type": "oscillator", "name": "Osc", "params": {"waveform": "saw_blep", "freq": 110.0, "amp": 0.4}},
    {"id": 2, "type": "filter", "name": "VCF", "params": {"mode": "lowpass", "cutoff": 800.0, "resonance": 4.0}},
    {"id": 3, "type": "lfo", "name": "lfo", "params": {"rate": 0.5, "bipolar": true}},
    {"id": 4, "type": "speaker_output", "name": "Out", "params": {"gain": 0.8}}
  ],
  "cables": [
    {"src_module_id": 1, "src_port": "out", "dst_module_id": 2, "dst_port": "in"},
    {"src_module_id": 3, "src_port": "cv", "dst_module_id": 2, "dst_port": "cutoff_cv"},
    {"src_module_id": 2, "src_port": "out", "dst_module_id": 4, "dst_port": "in"}
  ],
  "ui": {
    "node_positions": {"1": [40, 80], "2": [320, 80], "3": [40, 300], "4": [600, 80]},
    "zoom": 1.0,
    "window": {"width": 1280, "height": 800, "x": 100, "y": 60}
  }
}
```
(The editor writes every parameter of every module; partial `params` as above load fine.)

### 2.1 Load behaviour
| Situation | Result |
|---|---|
| Unknown module `type` | The whole load fails (error names the type). |
| Unknown parameter key (after alias mapping) | The whole load fails (error lists the known keys). |
| Parameter missing | Default — a patch saved before a parameter existed sounds as it did. |
| Parameter value of the wrong JSON type or out of range | Accepted verbatim; modules coerce and clamp when they read it (module files give the clamps). |
| Dead cable (missing module/port, wrong direction, kind mismatch, malformed entry) | Dropped with one warning line; the rest loads and renders exactly as if the cable had never been in the file. |
| Two cables into one input | Both kept, no warning (§4.2). |
| Duplicate module `id` | The later module silently replaces the earlier. |
| `ui` missing or not an object; `version` any value | Ignored. |

| Legacy alias (old key → canonical) | Module |
|---|---|
| `volume` → `amp` | `keyboard`, `midi_input` |
| `frequency` → `freq` | `crossover` |

- Aliases apply on load and on every parameter write; saving always writes the canonical key. If both keys appear, the later one in the object wins.

**Load warnings.** One plain-ASCII line per dropped cable, `type#id.port -> type#id.port: reason`, or `cable N: unreadable entry (…)`. Never saved; not part of patch identity. The GUI's status line says `Loaded: foo.json - N dead cable(s) dropped (list in <file>)`, the list goes to `~/.pysynthrack/crashes/load_<timestamp>_<stem>.txt` and the console; the CLI prints `warning: dropped dead cable: <line>` per cable. Saving afterwards writes the patch without them.

**Media paths** (the `path` of `sampler`, `convolver`, `file_player`) are stored verbatim. Absolute → used as-is. Relative → the first that exists of: the patch file's folder, that folder's parent, the process working directory, the install folder. A file that is not found or will not decode is handled per module (module files give details): `sampler` is silent and names the file once in the status bar ("<name>: could not load '<path>' - check the file exists …"), and does not retry while the resolved path string is unchanged, even across recompiles; `convolver` keeps sounding what it had (the previous IR, or a transparent unit impulse: the input delayed one block), reports nothing, and starts a new background load almost every block; `file_player` is silent and reports only on the console (with a queue, its skip shows as "Skipped unreadable …"). Resolution reruns at every compile; Save-As re-bases relative paths to the new folder (the strings are not rewritten). The file pickers store absolute paths. Exceptions: `disk_writer.path` is a destination — relative means inside `<Music>/PySynthRack/`; `wavetable_morph.file` is opened exactly as written (relative to the working directory).

**Not in the file:** runtime state (§6.4), load warnings, where the file was loaded from, and the global block size (a machine setting, `buffer_size` in `settings.json` in the platform config folder — never per patch).

## 3. Signals and value conventions

| Kind | Carries | Nominal range | Notes |
|---|---|---|---|
| `audio` | Sound | about −1.0…+1.0 | Not clipped between modules; only output buses clip (±1.0, §6.6). |
| `cv` | Control / modulation | Unbounded; unipolar 0…1 or bipolar ±1 typical; pitch 1 unit per octave | Full sample rate, like audio. |
| `gate` | On/off, triggers | `0.0` / `1.0` | High when > 0.5. |

- Every signal is a stream of float samples at fs; there is no separate control rate. The kind only governs which jacks may be cabled.
- Stereo travels as two cables (`out_l`/`out_r`, `in_l`/`in_r`, `left`/`right`); there is no stereo kind.

### 3.1 Pitch CV
- **1.0 CV unit = 1 octave** (1/12 = one semitone). **0.0 = C4 = MIDI note 60 = 261.6256 Hz.**
- Note ↔ Hz: equal temperament, A4 = MIDI 69 = 440 Hz, f = 440 · 2^((n − 69)/12). Note names are a letter, optional `#`/`b`, and an octave number (scientific pitch; C4 is middle C); the note pickers span C0…B8.
- On the convention: `cv_keyboard` (per slot (note − 60)/12, held through the release until the slot is reused), `sequencer` (step semitones/12), `quantizer`, `key_cv` (semitone mode), `chord`, `arpeggiator`, `sampler` (played note = 60 + 12·cv; the file plays at rate 1 when that note equals its `root`), `kick_drum` (tune + 12·cv).
- `oscillator.freq_cv` multiplies the oscillator's **own** base pitch: f = base · 2^cv, base = `freq` (default 440 Hz) or the note setting. To play the pitch bus in tune, set the base to C4 = 261.6256 Hz (the shipped examples do).
- Exceptions: `midi_input.pitch_cv` carries only the pitch-wheel offset (bend · `bend_range`/12, 0 at rest) — its notes play on its own internal voices; `keyboard` has no pitch output; `cv_to_frequency` uses its own three-point CV→Hz map (defaults 0 → 110 Hz, 0.5 → 440 Hz, 1 → 1760 Hz).

### 3.2 Gates and triggers
| Item | Convention |
|---|---|
| High | Sample > 0.5, strictly (0.5 and NaN are low). |
| Emitted gates | Exactly 0.0 or 1.0. |
| Rising edge ("trigger") | High at sample n, low at n − 1. Detected per sample; the previous sample carries across block boundaries. |
| Before a module's first block | The input counts as low, so a gate already high fires an edge at sample 0 (module files note exceptions). |
| Retrigger | Needs a fall to ≤ 0.5 and a new rise. |
| Emitted trigger pulses | Short gates; each module file gives the length (often 1–5 ms). |
| Note-source gates | Block-constant: they change only at block starts (§6.3). |
| Voice-buffer gate into a mono gate input | Summed (§5.4), so it reads high while any voice is high. |

> **Rebuild:** decision D1 makes gate ports cv ports, each module carrying a threshold pair (`gate_high` / `gate_low`) in place of the fixed 0.5, and compares voice rows before combining them. See [rebuild-decisions.md](rebuild-decisions.md).

### 3.3 Velocity
- A `cv` in 0…1. `midi_input.velocity_cv`: raw velocity/127 through the optional per-key calibration, per slot, block-constant, held for the slot's life (0 on empty slots). `keyboard` plays every note at 1.0 and has no velocity output.
- `vel`-style inputs scale a hit by max(0, value at the trigger's sample), latched per hit; a voice buffer collapses to its **loudest row** at that sample unless the module is voice-aware for that input.

### 3.4 The cv_depth house rule
Every modulatable `*_cv` input has a depth parameter in the target's natural unit per CV unit, labelled with that unit in the UI. **Depth 0 makes the input inert: output identical to unpatched.**

| Target family | Effective value | Typical default depth |
|---|---|---|
| Frequency, rate, tempo, time constant | base · 2^(d · cv) | `1.0` octave/unit (= 1 V/oct) |
| Musical pitch | semitones + d · cv | `12.0` st/unit (= 1 V/oct) |
| Q / resonance | Q · 2^(d · cv) | `1.0` doubling/unit |
| Level in dB | dB + d · cv | `6.0` or `12.0` dB/unit |
| Level, fraction, position (0…1) | clamp(x + d · cv) | `1.0` |
| Time in ms | ms + d · cv | e.g. `50.0` ms/unit |
| Linear frequency shift | Hz + d · cv | e.g. `200.0` Hz/unit |
| Counts (hits, fills) | n + round(d · cv at the edge) | e.g. `8.0` |

No depth knob: calibrated pitch inputs (`oscillator.freq_cv`, `kick_drum.pitch_cv`: fixed 1 octave/unit); fixed-law rate inputs (`function_generator` `rate_cv`/`rise_cv`/`fall_cv` and `slew` `rise_cv`/`fall_cv`: 1 octave of rate per unit, +1 = twice as fast); amplitude multipliers (`vca.cv`, `oscillator.amp_cv`, `noise.amp_cv`, `mixer` gain CVs, `matrix_mixer` column CVs, `vel` inputs: out = in × cv); converters whose parameters *are* the mapping (`cv_to_frequency`, `cv_scale`, `cv_offset`, the bridges, `schmitt`, `sequencer`); a few 1:1 inputs (e.g. `autopan.pan_cv`, `mid_side.width_cv`, `bernoulli_gate.p_cv`).

### 3.5 Reading a CV
| Mode | Definition | Consequence |
|---|---|---|
| Per sample | The value at each sample. | Smooth; audio-rate modulation possible. |
| Block mean | Arithmetic mean over the block (and over all rows when one value is needed), accumulated in ≥ 64-bit precision. | Steps at block boundaries; a **constant** CV gives the identical result at every block size. |
| Edge-latched | The value at the triggering edge's sample, held until the next edge. | Later moves do not affect the running event. |

- A non-finite (or empty) block mean reads as **0 — "no modulation", the module sits at its knob** — before any clamp, rounding or mode decision sees it.
- Block-rate exponential mappings (base · 2^e): e is clipped to **±64** before the power (tighter, per module: `clock` bpm ±6, `freeze` pitch ±4, `vowel` formant shift ±4, `cv_recorder` speed ±4, `function_generator` and `slew` rise/fall/rate ±5, `pitch_shifter` ±3 octaves); a non-finite e reads as 0. The per-sample `manual_cv` of `phaser` and `flanger` follow the same rule; other per-sample exponent paths (`oscillator.freq_cv`, `fm_op`, `ring_mod`, `supersaw`, `wavetable_morph`, `resampler`) are not clipped by it — their module files give their clamps.
- Clamps apply after modulation: a runaway CV pins a value at its rail; it never raises an error.

| NaN / inf, engine-wide | Behaviour |
|---|---|
| Block-mean reads, exponents | Non-finite → 0. |
| Voice collapses (sum / mean) | Not scrubbed: one NaN row poisons the collapsed signal. |
| Value fed back through a loop | Non-finite samples → 0 before reuse; counted (§4.3). |
| Output buses | Non-finite samples → 0, then clip; counted (§6.6). |
| CV meters | Show `nan`. |
| Anything else | Module-specific (module files). |

## 4. Cabling rules

### 4.1 Kinds and fan-out
Only same-kind ports connect; the bridge modules (`audio_to_cv`, `cv_to_audio`, `cv_to_frequency`, `schmitt`) convert. An output may feed any number of inputs; every consumer reads the same buffer, so there is no splitter.

> **Rebuild:** under D1, gate ports become cv ports, so any cv output can feed a gate input. Audio stays separate ([rebuild-decisions.md](rebuild-decisions.md)).

### 4.2 One cable per input
The editor refuses a second cable into a fed input; summing needs `mixer`, `combiner`, `cv_combiner` or `matrix_mixer`. A file that does carry two cables into one input loads both: the **first in cable-list order** feeds the input, the second is ignored for the signal but still counts for render ordering and loop detection.

### 4.3 Feedback loops
- Any cycle is legal, including a module patched into itself. At every compile, one cable per independent cycle becomes a **late-read**: its consumer hears the source's output from the **previous block**.
- Which cable: pass 1 walks the cables into a `matrix_mixer` in cable-list order; pass 2 walks every other cable in **reverse** cable-list order. A cable is marked when its destination can already reach its source through cables not yet marked (buffered-sink `fill` cables excluded). Net effect: a loop through a matrix closes at the matrix input; any other loop closes on its **last-drawn** cable, so the forward path stays instant; a self-patch is its own late cable. Deterministic for a given file.
- Latency: exactly one block on the late cable, zero everywhere else. Loop timing therefore depends on block size (an `eoc → trig` loop's period is its cycle plus one block).
- The first block after a loop forms, or after a block-size change, the late cable reads silence (a mono zero buffer). Previous-block values survive recompiles and Stop/Start.
- No built-in ceiling: a loop with gain > 1 grows until something clips. If a fed-back value goes non-finite its bad samples are zeroed and counted (loops readout `!K`, §6.7). `matrix_mixer`'s soft clip is the guarded way to close a loop.
- The editor draws late cables amber and thicker, reports "Loop closed: … reads one block late (feedback)", and counts them on the toolbar (`loops N`).
- Delayed by definition: a buffered sink's `fill` output always carries the previous block's value (0.5 with no live device stream); it never counts as a cycle or needs a late cable.

### 4.4 Render order
Modules render once per block in dependency order over all cables except late-reads and `fill` cables. Any dependency-respecting order gives the same result; the reference seeds a first-in-first-out queue with dependency-free modules in module order.

## 5. Polyphony

### 5.1 Layouts
- Every buffer is mono or a voice buffer of any row count from 1 to 16 — nothing pads to 16. `keyboard`, `cv_keyboard` and `midi_input` emit 16 rows; `chord` emits 4 (always 4, even with slots disabled); every other module passes on the row count it receives (`arpeggiator` turns a voice buffer into a mono line).
- Row index = voice slot. Downstream per-voice state is keyed by row, so a voice keeps its row (and its filter, envelope, phase) for as long as it occupies the slot.
- A voice-aware module sizes its per-voice state to the rows it receives; when its input layout changes (mono ↔ voice, or a different row count, e.g. re-cabled from a `keyboard` to a `chord`) it typically re-initialises that state, as if freshly added.
- Sinks and every summing collapse accept any row count.

### 5.2 Voice slots (keyboard, cv_keyboard, midi_input)
| Slot state | Key | Pedal | Gating (gate high) |
|---|---|---|---|
| Empty | — | — | no |
| Held | down | any | yes |
| Sustained | released while the pedal was down | down | yes |
| Released | up | — | no (the voice's release tail may still sound) |

- Note-on for a note already **Held** → same slot, velocity updated, no new voice (its gate stays high, so no new edge).
- Otherwise the lowest-numbered Empty slot; if none, steal: oldest Released → oldest Sustained → oldest Held ("oldest" = least recently allocated).
- Note-off: Held → Sustained if the pedal is down, else Released. Pedal up: every Sustained slot → Released. MIDI note-on with velocity 0 is a note-off.
- A Released slot keeps its note so its tail plays on; re-striking that note takes another slot. Slots return to Empty only on panic (all notes off), so once 16 slots have been used every new note steals.
- Panic happens on Stop for the computer-keyboard modules (`keyboard`, `cv_keyboard`, `cv_gates`, `key_trigger`); closing a MIDI port (Stop, or the module leaving the patch) clears `midi_input`'s slots and also resets pedal, wheel and aftertouch.
- Renderers read the slot table once per block: events land at the next block start, and several events inside one block are seen only as their net result.

### 5.3 Row contents ("active" voices)
| Slot state | `out` (keyboard, midi_input) | `gate` | `pitch_cv` (cv_keyboard) | `velocity_cv` (midi_input) |
|---|---|---|---|---|
| Empty | 0 | 0 | 0 | 0 |
| Held / Sustained | tone | 1 | note | note's velocity |
| Released | release tail | 0 | note (until reused) | note's velocity |

- A row is *active* while its slot is non-empty. A slot given a new note restarts that row's internal tone.
- Voice-aware modules process every row every block, idle rows included: an idle row of a voice-aware oscillator still oscillates at its base pitch; the per-voice envelope/VCA is what silences it.

### 5.4 How layouts combine
| Situation | Rule |
|---|---|
| Voice-aware module, voice-buffer input | Per-row processing with independent per-row state. The output takes the layout of the module's layout-deciding input (named in each module file). |
| Mono signal into a voice-aware module beside a voice buffer | Shared by every row. |
| Mono-only input (the default for any input not read per voice) | **Sum** of the rows (the house collapse): audio, gates (→ any voice high), sidechain/key inputs of a mono module, and every shared CV not named in the next row — e.g. `crossover.freq_cv`, `sweep_eq.freq_cv`, all twelve `motion_eq` CVs, `vowel.vowel_cv`/`formant_cv`, `compressor.threshold_cv`, the `reverb` CVs, `drift.rate_cv`, the `rate_cv` of `autopan`, `chorus`, `flanger` and `phaser` (and the last two's `manual_cv`), the `function_generator` and `slew` rate CVs, `euclidean.fills_cv`, `burst.count_cv`, `bernoulli_gate.p_cv`, the `mixer` gain CVs, `mid_side.width_cv`. |
| Shared control in a module that averages | **Mean** of the rows, idle rows included. Always: `autopan.pan_cv` (per sample), `bitcrusher.bits_cv`/`rate_cv`, `clock.bpm_cv`/`swing_cv`, `cv_recorder.speed_cv`, `freeze.pitch_cv`/`width_cv`, `granular.position_cv`, `loudness.level_cv`, `tilt_eq.tilt_cv`, stereo speaker `pan_cv`/`width_cv`. Only when the CV cannot be read row by row (mono audio, or a different row count): the `filter` CVs, `delay.time_cv`, `pitch_shifter`/`resampler` `pitch_cv`, `supersaw.detune_cv`, `sample_hold.prob_cv`, and the `compressor`/`noise_gate` `sidechain` beside a voice-buffer `in`. |
| Level latched at a trigger (drum `vel`) | Loudest row at the edge sample (§3.3); also `kick_drum.pitch_cv`. |
| Two voice buffers with different row counts (e.g. 16-row `keyboard` audio and a 4-row `chord`-driven envelope) | Module-specific: `sampler`, `organ` and the physical models take the larger count and give a shorter input's row 0 to the rows it lacks; `fm_op`, `ring_mod`, `freq_shifter` sum the mismatched input to mono and share it; the second group of the averaging row takes the mean; `cv_math` cuts both operands to the **smaller** count and drops the extra rows. These fail, which silences the whole engine (§6.8): `vca` (`audio` × `cv`), `matrix_mixer` (inputs meeting in one column, or an input and that column's CV), `oscillator` (any two of `freq_cv`/`amp_cv`/`pw_cv`), `supersaw` and `wavetable_morph` (`freq_cv` × `amp_cv`), `distortion` (`in` × `drive_cv`), `waveshaper` (`in` × `fold_cv`), `sample_hold` (`in` × `trig`). A one-row voice buffer is shared like mono, except that `sample_hold` fails on it and `distortion`/`waveshaper` fail on a one-row `in` against a wider CV. A port should define one rule. |

- Sum or mean is decided per input; each module file states which.
- A collapse is the exact sum (or mean) of the rows, rounded once, so the mix never depends on which slot holds which voice.
- Summing a pitch CV is meaningless; route pitch to voice-aware inputs.
- **Sinks:** every speaker sums its audio rows into its bus; its shared CVs use the mean.

## 6. Engine timing and output

### 6.1 Rates and block sizes
| Item | Value | Where it comes from |
|---|---|---|
| Sample rate | 44100 Hz, fixed (GUI, CLI play, offline render) | Engine default; no setting. |
| Main block size | 64, 128, 256, 384, 512, 768 or 1024 frames; default 512 | Toolbar slider, saved as the machine setting `buffer_size` (any number snaps to the nearest stop, ties to the smaller; junk → 512). Read at Start; the slider is disabled while running. |
| Offline render block | 512 | Fixed. |
| Routed device streams | Own device block | Sink parameters (see the sink module files). |

Modules must work at any fs (all times and frequencies are in s / Hz) and any block length — odd lengths, single samples, and a length that changes between blocks with state kept. Reference exceptions (a port should keep state instead; the module files give details): on a block-length change `convolver` and `tape` restart from silence (the tail in flight is lost), `granular` keeps its recorded history but drops the grains in flight and restarts its grain scheduler, and `bowed` and `wind` re-initialise every voice (a held note restarts from silence); the latencies of `pitch_shifter` and `resampler` depend on the block length. In the reference this bites only when Start applies a new buffer size: the live engine never varies the length while running, and an offline render uses full blocks throughout (trimming the last one afterwards).

### 6.2 One block, in order
1. Publish the delayed values: each buffered sink's `fill`, each late cable's previous-block buffer.
2. Render every module once in dependency order; each output port holds one buffer for the block.
3. Keep the late sources' fresh outputs for the next block (non-finite samples → 0, counted).
4. CV meters: the mean of every `cv` output.
5. Drain the sinks, in module order, into buses: the stereo master bus, or the device bus of a routed sink's stream (§6.6).
6. Each bus: non-finite samples → 0, then hard clip to ±1.0.
7. Governed buffered sinks time-stretch their bus (sink module files).
8. Master bus → main device; device buses → their rings.

### 6.3 When edits take effect
| Edit | Effect |
|---|---|
| Parameter value | Written to the patch at once; modules read parameters every block, so it takes effect from the next block (some modules smooth or latch — module files). No recompile, no state reset. Edits made while stopped are kept and saved. |
| Routed sink `device`, `buffer_size`, `device_block`, `buffers` while running | Only that sink's device stream is rebuilt (§6.6). |
| Add/remove module, add/remove cable | Recompile if running, effective next block. State kept for every module whose id and type are unchanged; a removed module's state is discarded (§6.4). |
| New patch, open a patch | See §6.4. |
| Global block size | Next Start. |
| Computer-key / MIDI note events | Applied at the next block start (up to one block of jitter); note-source gates are block-constant. |

A compile also recomputes the late cables, re-resolves media paths and starts background loads for changed ones (whether a failed load is retried differs per module, §2.1), (re)opens MIDI ports, resets meter clip counters, and re-enables rendering after a crash (§6.8).

### 6.4 State lifetime and transport
Runtime state is never saved. It comes in two kinds:
- **Engine-side module state** — oscillator/LFO/clock phases and sample counts, envelope stages, filter and delay memories, sequencer steps, recorded `cv_recorder` loops, loaded media, feedback-loop buffers. Keyed by (module id, type); created at the module's first block; discarded only when a compile finds that id gone or holding another type (plus the per-voice re-initialisation of §5.1).
- **Controller state on the module itself** — note-source voice slots, MIDI wheel/pedal/aftertouch, `key_trigger` and `cv_gates` key states. Belongs to the patch: an opened patch starts with fresh controllers.

| Event | Engine-side module state | What else happens / resets |
|---|---|---|
| Parameter edit | Kept. | Next block reads the new value. |
| Recompile (structural edit while running) | Kept for every module whose (id, type) survives; dropped for removed or retyped modules. | Late cables recomputed; media paths re-resolved and changed media reloaded; MIDI ports (re)opened; meter clip counters zeroed; crash latch cleared (§6.8). |
| New patch while running | All dropped (an empty patch is compiled). | — |
| Start | Kept (Start applies the block size, then compiles). | Main and routed streams opened; DSP-load and xrun statistics zeroed. The app opens stopped, with `hello_sine.json` loaded. |
| Stop | Kept: **everything resumes where it was at the next Start** (phases, sequencer steps, delay tails, loop buffers). | Every stream closed; buffered-sink governor state dropped; captured mic input dropped; `disk_writer` takes finalised; `file_player` playheads back to the start; MIDI ports closed (their slots, pedal, wheel, aftertouch cleared); computer-keyboard modules panicked. |
| Open a patch, or New while stopped | Not touched until the next Start, whose compile keeps it for every module whose (id, type) matches one in the previously compiled patch: the new patch **inherits** e.g. a clock's phase, a sequencer's step, a recorded loop, a delay tail. A late cable whose source has the same (id, port) and block size hears the old loop's last block once. | Audio stopped (not restarted); editor rebuilt; controllers fresh. |

The reference never clears engine-side state on load; that inheritance is almost certainly unintended (flagged) — a port should start an opened patch from fresh state.

### 6.5 Latency
| Path | Latency |
|---|---|
| Ordinary cable | 0 samples (same block). |
| Late-read (loop-closing) cable, buffered sink `fill` | Exactly 1 block. |
| Parameter edits, key/MIDI events | Next block start (0–1 block). |
| Main output | The block itself plus the host's buffering (default device, default high-latency setting; host-API dependent, not controlled by the engine). |
| Routed device output | Plus the ring's queued samples (and the governed stretch) — sink module files. |
| Inside modules | Per module file (lookahead, oversampling, grains…). |

### 6.6 Output path
- **Main stream.** The host's default output device, stereo, block-size frames per callback, at fs. Each callback renders the graph once; the master bus goes straight to the device. If the patch has a `mic_input` at Start, the stream is full-duplex, input from the first `mic_input`'s device (1–2 channels), and captured audio enters the graph in the same block; if duplex will not open, output-only, and the mic is silent. (A `mic_input` added while running stays silent until the next Start.)
- **Master bus** = the sum of every sink not routed to a named device (mono speakers always; stereo sinks with an empty `device`).
- **Routed streams.** One extra stereo stream per distinct stream key (device + ring block + device block + ring blocks — see the sink files). Sinks with the same key sum into one bus; the same device under different keys gets separate streams.
- **Ring** between render and device, counted in samples (push and pull sizes may differ). Full → the oldest samples are overwritten (`drop`). Empty → the device's pull is zero-padded (`under`, counted only after the ring first holds one device block). Host-flagged underflow on that stream → `late`. Buffered sinks start their ring half full of silence; the plain specific sink starts empty. The two clocks drift apart freely unless a buffered sink's governor corrects it.
- **Device open.** The asked device block, then halvings down to 256, then the device's own choice. An unknown or ambiguous device name fails at once. A stream that opens at no size leaves its sinks silent, says "could not open", and is retried at the next stream change.
- **Live changes** rebuild only the affected stream; a stream rebuilt on the same device is closed before its replacement opens. Close failures are reported in the status bar and retried at Stop.
- Left and right of every bus always travel together; the engine never shifts one side against the other.

### 6.7 Readouts (defined quantities)
| Readout | Definition | Display |
|---|---|---|
| DSP load | Per block: render time ÷ (frames / fs). Smoothed s ← 0.9·s + 0.1·load each block; peak since Start; overloads = blocks with load > 1. Reset at Start. | `DSP n%`, n = round(100·s); grey stopped, green < 50 %, amber < 80 %, red ≥ 80 %. |
| xrun | Main-stream callbacks the host flagged as output underflow since Start (input overflows counted apart, not shown). | `xrun n`; green 0, amber 1–9, red ≥ 10. Tooltip: underflows with load ≥ 80 % → "patch too expensive", otherwise → "callback arriving late". |
| Host API | Name of the host audio API the main stream opened on. | `api <name>`; `api --` when stopped. |
| Loops | N = late cables in the current patch; K = fed-back buffers that needed scrubbing, one per late source per block (§4.3), not reset at Start. | `loops --`, `loops N`, `loops N !K` (amber). |
| Sink scrubs | Blocks whose output bus carried NaN/inf; not reset at Start. | Status-bar message when the count rises. |
| CV meters | Per `cv` output: mean of the last block. | Auto-ranging bar under each `cv` port. |

### 6.8 Failure
The first unhandled error while rendering silences every output (routed streams starve to silence) until the next compile; one crash report per compile goes to `~/.pysynthrack/crashes/`. The crashed block does not touch the DSP statistics.

### 6.9 Offline render
`--render out.wav --patch p.json --seconds S [--mono]`: no device opened; fs 44100, block 512; the **master bus only** (device-routed sinks are absent; buffered `fill` reads 0.5); exactly round(S·fs) frames; 16-bit PCM, sample = round(clip(x, ±1) · 32767); `--mono` writes the mean of L and R; never normalised; prints the peak and warns when silent or ≥ 0.999. Background media loads are not awaited, so a sampler / convolver / file_player can be silent (or dry) for the opening blocks.

## 7. Backends
- **`numpy` backend — the reference.** Implements every module and everything in this chapter. For a port, its behaviour is the spec.
- **`pyo` backend — parked.** Builds only `oscillator` and the three mono speakers; every other type is a silent stub that prints a notice. Not part of the spec.
- Selection: numpy first; `--backend numpy|pyo` or the environment variable `PYSYNTHRACK_BACKEND` overrides.

## 8. House invariants (requirements for a port)
Pinned by tests across modules; every module meets them or its file states the tolerance.
1. **One voice = mono.** A one-row voice buffer renders, on that row, exactly what the mono path renders from the same signal (bit-identical in the reference for nearly every module).
2. **Rows are independent.** A row's output depends only on its own inputs plus shared mono inputs and parameters — no cross-talk.
3. **Neutral settings are exact.** `mix` 0 outputs the dry input sample for sample; depth 0 (or a zero CV on a per-sample rate path) equals unpatched; each module's documented neutral setting is a bit-exact passthrough or a pure delay.
4. **Block-size independence.** Renders at blocks of 64, 128, 512 and 1000 (and single samples) are identical over seconds of audio: event timing counts integer samples from absolute positions, never accumulates a per-block float phase. Block-mean CV paths are exact under a constant CV; under a moving CV only their step positions move. Feedback loops are block-size dependent by design.
5. **Never crash, never emit garbage.** Absurd or non-finite CVs (1e6, NaN, inf) cannot raise; non-finite block means read as "no modulation"; every output bus is finite and within ±1.0.
6. **Order-independent mixing.** Collapsing voices gives the same result whichever slots the voices occupy.
7. **Conventions.** Gate high > 0.5; pitch 1 V/oct with C4 = 0 V; every new `*_cv` input has a depth in natural units; a missing parameter loads as its default.
8. **Loader.** A dead cable is dropped and reported, and the patch renders exactly as if it had never been written; shipped examples load with no warnings, compile with no unplaceable cycle members, and render finite.
9. **Loops.** A late cable carries exactly the previous block (one generation per block); a fresh loop's first block reads silence; a runaway loop stays finite and is counted.
10. **Continuity across edits.** Recompiling (adding a cable or module elsewhere) keeps every surviving module's state — no click, no restart; editing the patch while audio runs never crashes the render.

## Reconstruction notes
- The reference carries inter-module buffers as 32-bit floats and takes block means, voice collapses and most module state in 64-bit; "bit-identical" claims in module files assume that split.
- Render order is Kahn's topological sort; loop-closing cables are found by a reachability search per cable, in the two passes of §4.3.
- **Rounding.** Where the reference rounds a time or a count to whole samples (or a CV to whole steps), it rounds half to even, and tested lengths sit on those ties: the `limiter`'s 5 ms lookahead is 220.5 samples at 44.1 kHz and gives 220, the `quantizer`'s 5 ms `changed` pulse likewise 220, and an 8 Hz tick of 5512.5 samples gives the 5512-sample `burst` spacing and `clock_divider` `div2` gate. A port must use banker's rounding there (C `rint`/`nearbyint` in the default mode, C# `Math.Round`'s default), not half-away-from-zero (C/C++ `round`). The few quantities floored, ceiled or rounded half-up instead say so in their module files (e.g. the `resampler` window, `granular` onsets, the `cv_recorder` speed grid).
- Device I/O is PortAudio through sounddevice, on the host's default API (MME on Windows by default).
