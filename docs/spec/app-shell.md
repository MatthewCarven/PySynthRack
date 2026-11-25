# App shell
> The application around the rack as a user meets it: window and node editor, menus and toolbar, keyboard and mouse, parameter controls, settings, errors, command line and packaging.

Reference: `src/pysynthrack/ui/app.py` and its `ui/*.py` helpers, `__main__.py`, `cli.py`, `settings.py`, `_crash.py`, `packaging/` at HEAD 486bbe9. The patch file's `ui` block, the readout definitions and engine timing live in [engine-and-conventions.md](engine-and-conventions.md), cited here as E§n. Per-module controls, panels and readouts are in the module files. Items marked *(toolkit)* come from the reference GUI toolkit (DearPyGui and its node editor), not from PySynthRack code. A port may swap in its own toolkit's idioms for those. Suspected bugs and open questions are in `extraction/flags/C0b-app-shell.md`.

## 1. Main window and node editor

### 1.1 Window
| Item | Behaviour |
|---|---|
| Window | Title `PySynthRack v0.1`. Opens at 1280 × 800 at the OS default position, every launch. Uses `packaging/icon.ico` as its icon when that file exists (optional). |
| Layout, top to bottom | Menu bar (§2.1) · toolbar row (§2.2), which also holds the status text · separator · a grey hint line, `Drag from an output jack (right) to an input jack (left) to patch a cable. Click a cable or node and press Delete to remove it.` · the node editor, which fills the rest. |
| Startup | Audio is stopped. `examples/hello_sine.json` is auto-loaded if present; if that load fails, the error goes to the console only and the app starts empty. The status reads `Backend: <backend>  \|  sr=44100`. |
| Exit | File ▸ Quit or closing the window. Audio stops; nothing is saved; there is no prompt. |
| Canvas | Unbounded. Pan with a middle-mouse drag *(toolkit)*; an overview minimap sits in a corner *(toolkit)*. The pan offset is never saved. |

### 1.2 Adding modules
- The **Add module** menu has one submenu per category, in this fixed order: Sources, Filters & EQ, Effects, Modulation, Routing & VCA, CV & Utilities, Outputs. Empty categories are skipped. A type with any other category would get a trailing submenu (submenus sorted by name); no such type exists.
- The menu items are the **type strings themselves** (`oscillator`, `buffered_specific_speaker_output`, …), sorted in plain character-code order, so `key_cv` < `key_trigger` < `keyboard`. Counts at HEAD: 23 / 8 / 24 / 18 / 7 / 14 / 8, which is 102 types.
- Picking an item adds a module with the next id, `name` set to the type string and every parameter at its default. Its node is placed as in §1.3. If audio is running, the patch recompiles (E§6.3).

### 1.3 Node placement
- Node positions are canvas coordinates at 100 % zoom. On screen they are multiplied by the zoom factor (§2.4).
- **Auto-placement** first tries a cascade spot. The first node goes at (40, 40); each later one moves x ← (x + 220) mod 800 and y ← (y + 60) mod 500. If a nominal 180 × 200 node there would come within 12 px of an existing node, the app scans a 40-px grid (x 40…1640, y 40…1040), row by row, and takes the first clear spot. If no spot is clear, the node goes on the cascade spot anyway. (The reason: in the reference toolkit, a title bar that overlaps another node's control loses its clicks to that control.)
- **Open** puts each node at its saved `ui.node_positions` entry (E§2). Nodes without an entry are auto-placed, and the cascade restarts at (40, 40) on Open and on New. Nodes created during one load cannot see each other's size, so several auto-placed nodes simply follow the cascade.
- Nodes move by dragging their title bar *(toolkit)*. Positions reach the patch only when a save captures them.

### 1.4 What a node shows
| Part | Content |
|---|---|
| Title | `name (#id)`. The name cannot be edited in the editor. |
| Input rows (top) | One row per input port: a pin on the left and the label `< port`. |
| Parameter rows | One control per parameter, with no pin, in the type's parameter order (§4.1). Some types replace rows with a panel (see the module files). |
| Extras | Module-specific buttons, readouts, scopes and pickers (see the module files). |
| Output rows (bottom) | One row per output port: the label `port >` and a pin on the right. Every `cv` output also shows a live meter bar under its label (§4.4). Audio and gate outputs have none. |

All pins look the same: the reference shows a port's kind (audio, cv or gate) nowhere on the node. A node sizes itself to fit its contents.

### 1.5 Cables
| Action | Result |
|---|---|
| Drag from a pin to a pin of the other direction on another node | The connection is checked (E§1.5) and always recorded as output → input *(toolkit)*. If accepted, the cable is drawn and appended to the cable list, the patch recompiles if running, and loop colouring is refreshed. If refused, nothing is drawn. |
| The new cable closes a feedback loop | The loop-closing cable (E§4.3) is drawn amber (RGB 235,160,40; 255,200,90 when hovered or selected) and 4 px thick. The status reads `Loop closed: <src> -> <dst> reads one block late (feedback)`, where each end is `type#id.port`. Colouring is recomputed on every cable or module change, whether or not audio is running. |
| Kinds differ | Refused. Status: `Cannot connect: Cannot connect <type>.<port> (<kind>) -> <type>.<port> (<kind>): incompatible.` |
| Input already fed | Refused. Status: `Cannot connect: <type>.<port> already has an incoming cable from module id <N>. Disconnect it first.` |
| Backwards drag | Status `Cables must go output -> input.` This check is defensive; the toolkit never produces such a drag. |
| Same node, or a duplicate | Refused silently by the toolkit. For the same-node case this is believed, not verified. Self-patches loaded from a file are drawn and work. |
| Remove a cable | Select it and press Delete, or Ctrl+click-drag its end off the pin *(toolkit; see flags)*. Deleting a module removes all of its cables. |

### 1.6 Selection and deletion
- Click a node or cable to select it; drag on empty canvas to box-select *(toolkit)*.
- **Delete** removes every selected cable, then every selected node together with its cables. The patch recompiles once if running, and the status reads `Deleted: <n> cable(s), <m> node(s)`, where n and m count what was selected. With nothing selected, Delete does nothing.
- Backspace does not delete. There is no undo, no copy/paste and no duplicate.

## 2. Menus and toolbar

### 2.1 File menu
| Item | Behaviour |
|---|---|
| New patch | Releases every held key (panic), clears the canvas, resets zoom to 100 % and starts an empty patch (ids restart at 1). The transport is left as it is: if audio is running, the empty patch is compiled, which means silence. The window is not resized. Status `New patch`. |
| Open... | Opens the dialog `Open patch`, starting in the examples folder, with filters `.json` and `.*`. Picking a file stops audio if it is running (it does not restart, and the Buffer slider stays greyed out until the next Start/Stop; see flags), then clears the canvas, resets zoom to 100 %, builds the nodes and cables, and applies the saved `ui.zoom` and `ui.window` (E§2). Status `Loaded: <file name>`; if the loader dropped cables, ` - <N> dead cable(s) dropped (list in <report path>)` is appended (E§2.1). On failure: `Open failed: <error>`. |
| Save as... | Opens the dialog `Save patch as`, starting in the examples folder with the name `patch.json` and filters `.json` and `.*`. `.json` is appended unless the name already ends in it (any case). Node positions (divided by the zoom), the zoom and the window size and position are written into `ui`, then the file is written. An existing file is overwritten with no prompt from the app. Status `Saved: <full path>`, or `Save failed: <error>`. |
| Quit | Exits (§1.1). |

There is no plain Save and no current-file name (the title never changes). There is no recent-files list and no examples menu; the Open dialog simply starts in the examples folder. Nothing tracks unsaved changes, and New, Open and Quit never ask.

### 2.2 Toolbar row, left to right
| Element | Behaviour |
|---|---|
| `Start audio` / `Stop audio` | Toggles the transport (E§6.4). **Start** applies the buffer size, compiles and opens the streams. The button then reads `Stop audio`, the Buffer slider greys out, and the status reads `Backend: <name>  \|  running  \|  buffer <N>`. If Start fails, audio stays stopped and the status reads `Audio start failed: <error>`. **Stop** closes the streams and panics the computer-keyboard modules (note and raw-key). The slider re-enables, and the status reads `Backend: <name>  \|  stopped`. There is no keyboard shortcut. |
| Status text | One line (§2.5). It sits in this row, so a long message pushes the controls after it to the right. |
| `Zoom` slider and `Reset` button | See §2.4. |
| `Buffer` slider | See §2.3. |
| `DSP`, `xrun`, `api`, `loops` | Readouts defined in E§6.7, refreshed every GUI frame. Each has a tooltip. DSP explains the figure (share of the block budget; over 100 % = missed real time). xrun gives the load-vs-underflow diagnosis (`Audio stopped.` while stopped). api names the host audio API. loops lists each late cable (`<src> -> <dst>  (reads one block late)`) and, after scrubs, suggests a limiter or a `matrix_mixer` to close the loop. |

### 2.3 Buffer size
- The slider has seven stops: 64, 128, 256, 384, 512, 768 and 1024 frames. The handle shows the frame count, not the stop index.
- Its starting value is the saved `buffer_size` setting (§5), or 512 if there is none.
- It can be changed only while audio is stopped (it is greyed out while running). Each change is written to the settings file at once and takes effect at the next Start (E§6.1).

### 2.4 Zoom
| Item | Behaviour |
|---|---|
| Range | 25 % to 300 % (factor 0.25 to 3.0), default 100 %. |
| Slider | Integer percent, clamped to the range, displayed as `<n>%`. |
| Step (keys and wheel) | Multiply by 1.1 to zoom in, divide by 1.1 to zoom out, then clamp. From 100 % that gives 110, 121, … % and 91, 83, … %; one step in and one out land exactly back. |
| Keys | Ctrl + `=`/`+` zooms in, Ctrl + `-` zooms out, Ctrl + `0` returns to 100 %; main row and numpad both work, with or without Shift. One step per physical press; auto-repeat is ignored. |
| Wheel | Ctrl + wheel with the pointer not over a parameter control: one step per notch, wheel up = in. |
| `Reset` | Returns to 100 %. |
| Effect | All text in the window scales, toolbar and menus included, and nodes resize with their text. Every node position is multiplied about the canvas origin by the same ratio. Control widths are fixed pixels and do not scale; neither do pins. |
| Persistence | Per patch (`ui.zoom`, E§2): captured on save and re-applied on Open. New resets it to 100 %. It is not a setting. |

### 2.5 Status line
One line of plain ASCII. Each message replaces the last; there is no history, no timeout and never a dialog. Event messages appear in §1, §2 and §6, and module messages in the module files. The conditions below are checked every GUI frame, and each new occurrence is reported once.

| Condition | Message |
|---|---|
| A media file did not load | `<name>: could not load '<path>' - check the file exists (relative paths are looked up next to the patch, then in the folder you launched from)`. Reported once per (module, path), then again after the next compile or load. |
| A routed sink's stream fell back to another size, or failed | `<name>: '<device>' would not open with <asked>-sample blocks - playing on <got> instead (the ring is still sized for <ring>)`, or `<name>: could not open '<device>' at any buffer size (<error>) - this sink is silent`. Once per state. Stream-close errors are joined with ` \| `. |
| Output samples were scrubbed (NaN/inf) | `Output: <n> block(s) carried NaN/inf and were silenced before the speakers - …`, whenever the count rises (E§6.7). |
| A `disk_writer` take opened, or failed to | `Recording -> <path>`, or `Recording FAILED - cannot open <path>: <reason>`. |
| Rare internal failures | `Recompile failed: <error>`, `Param error: <error>`, `Scroll error: <error>`, `Could not add <type>: <error>`. |

## 3. Keyboard and mouse

### 3.1 Every input the app binds
| Input | When | Action |
|---|---|---|
| Delete | Always, even while a text field has focus | Deletes the selection (§1.6). |
| Ctrl + `=`/`+`, `-`, `0` | Any | Zoom in / out / 100 % (§2.4). |
| Ctrl + wheel | Pointer not over a parameter control | Zoom step (§2.4). |
| Wheel; Shift + wheel; Ctrl + wheel | Pointer over a parameter control | Nudge the value by one step, ×10 or ÷10 (§4.5). |
| Note keys (§3.2) | Always | Note on/off to the keyboard-type modules. |
| Bindable keys (§3.4) | No Ctrl or Alt held and no text field focused, or a Learn is armed | Press/release to `key_trigger` and `key_cv`, or bind the key (§3.3). |
| Ctrl+click a slider; double-click or Ctrl+click a drag field *(toolkit)* | Any | Type a value (§4.2). |
| Left-drag between pins; Ctrl+click-drag a cable end; drag a title bar; middle-drag the canvas; click or box-drag *(toolkit)* | Any | Connect; detach; move a node; pan; select. |

Nothing else is bound. There are no shortcuts for transport or file commands, no undo/redo, no copy/paste/duplicate, no select-all, no octave-shift keys and no right-click menus. Key events reach the app only while its window has focus, and nothing special happens when focus is lost.

### 3.2 Computer-keyboard note map
Used by `keyboard`, `cv_keyboard` and `cv_gates`.

| Key | A | W | S | E | D | F | T | G | Y | H | U | J | K | O | L | P | ; |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Offset (st) | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 |

- Note = 12 · (`octave` + 1) + offset, using each module's own `octave` parameter (0–8, default 4). At octave 4 that spans A = C4 (MIDI 60) to `;` = E5 (MIDI 76). `cv_gates` has no `octave`: it always uses 4, so offset *i* drives its output *i*.
- **In the reference, `;` is dead.** The toolkit names that key `Colon`, and the map asks for `Semicolon`. Only the first 16 keys sound, so the top note (E5 at octave 4) and `cv_gates`' `e5` output cannot be played from the keyboard. A port should implement all 17 keys.
- A press sends note-on to every such module in the patch, in module order; a release sends note-off, mapped with the module's *current* octave. Notes play at velocity 1.0. Events land at the next block start (E§6.3).
- OS auto-repeat is ignored: one note-on per physical press, tracked per key across all modules.
- Note keys are delivered no matter which modifiers are held, whether a text field has focus, or whether a Learn is armed. So typing `a` into a path field plays C.
- **Panic**, which releases every held note and key, happens on Stop, New and Open.

### 3.3 Raw-key capture (`key_trigger`, `key_cv`)
- Every press of a bindable key (§3.4) is debounced on its own, separately from the note keys. Then:
  1. If a node's **Learn** is armed, the key is bound to that node's `key`, Learn ends, and the press goes no further. Learn accepts a key even with modifiers held or a text field focused.
  2. Otherwise the press is ignored if Ctrl or Alt is held, or if a text field has focus.
  3. Otherwise it goes by name to every `key_trigger` and `key_cv`, and each node checks it against its own `key`.
- Releases are always delivered, so a gate cannot stick on.
- Keys outside the bindable set (Delete, Backspace, Escape, Tab, Enter, arrows, function keys, numpad, modifiers) never reach these modules.
- Only one Learn can be armed at a time; the Learn button, its captions and its status messages are described in `key_trigger.md`.
- Raw capture and the note map run side by side, so one key can play a note and fire a trigger at once.

### 3.4 Key names saved in patches (`key_trigger.key`, `key_cv.key`)
| Physical key (US layout) | Saved string |
|---|---|
| A … Z | `A` … `Z` (Shift makes no difference) |
| 0 … 9, main row | `0` … `9` (numpad digits cannot be bound) |
| Space | `Spacebar` |
| `,` `.` `/` | `Comma`, `Period`, `Slash` |
| `'` | `Quote` |
| `[` `]` `\` | `Open_Brace`, `Close_Brace`, `Backslash` |
| `-` (main row) | `Minus` |
| `=` | `Plus` (names the key, not the shifted character) |
| `` ` `` | `Tilde` |
| `;` | Cannot be bound in the reference (the toolkit calls it `Colon`, which is not on the list) |

- Matching is exact and case-sensitive; `""` means unbound. The strings are the toolkit's key identifiers, which name OS virtual keys, so on a non-US layout the letter keys follow their printed letters. The note map identifies keys the same way.
- The reference's list also contains `Space`, `Semicolon`, `Apostrophe`, `Equal` and `Backtick`. Neither toolkit version supplies keys by those names, so they are never saved, and a file containing one matches no key. A port should accept every spelling on load and write the spellings in the table.

### 3.5 Modifiers
| Modifier | Effect |
|---|---|
| Ctrl | Makes zoom chords (§2.4) and fine wheel nudges (÷10, §4.5). Blocks raw-key presses (§3.3). With the mouse *(toolkit)*: type a value into a slider; detach a cable. |
| Alt | Blocks raw-key presses only. |
| Shift | Makes coarse wheel nudges (×10). Ignored by both the note map and raw keys. |
| (none affect) | The note keys and Delete. |

### 3.6 Text fields and focus
- The only text fields are the file-path fields (`path` on `sampler`, `convolver`, `file_player` and `disk_writer`, and `wavetable_morph.file`) and the generic free-text fallback, which no visible parameter uses at HEAD. They commit on every keystroke; Enter is not needed.
- While one of them has focus, raw-key presses are blocked (§3.3). Nothing else is: note keys still play, Delete still deletes the selection, and Ctrl zoom chords still work.
- A number control in typed-entry mode does not count as a text field.

## 4. Parameter editing

### 4.1 Control kinds
| Parameter type | Reference control | Value written |
|---|---|---|
| bool | Checkbox | `true` / `false` |
| enum (fixed string list) | Dropdown listing the module's own options | the option string |
| float | Drag field (click and drag) or slider, with the module's range. The display format carries the unit (`%.3f s`, `%.0f Hz`, `%.2f oct/unit`, `%.1f dB` …); the toolkit default is 3 decimals. | number |
| int | Integer slider for small ranges, integer drag (e.g. every `seed`, 0–999 999), or a dropdown for enumerated sizes (converted back to a number) | integer |
| file path | Text field plus `Browse...` (a file dialog; `disk_writer` gets a save-style one) | string |
| key name | `Learn` button and caption (§3.3) | key string |
| device name | Device dropdown plus `Refresh` | device string |
| object (`midi_input.velocity_curve`) | A button that opens a dialog | object |
| array (`file_player.playlist`) | List box with Add / Remove / Clear | array |

Each control is labelled with the parameter key, sometimes with a hint added. A few modules swap whole groups of rows for panels (fader banks, step grids, a gain matrix); those are covered in their module files.

### 4.2 Ranges and typed values
- Dragging or sliding stays within the control's range.
- A typed value can go beyond the range: Ctrl+click a slider, or double-click or Ctrl+click a drag field *(toolkit)*. The exceptions, which clamp typed values too, are the Zoom slider, the Buffer slider and `scope.glow_frames`.
- A drag field with no range (at HEAD, `sampler.level` and `vowel.mix`) is unlimited in both ways.
- Neither the app nor the model clamps or converts: the patch stores whatever the control produced, and modules clamp when they read the value. This is why module files give both a "UI" range and an "engine" clamp.
- A dropdown shows an off-list value from a file as-is, but can only write values from its list.

### 4.3 Live update
- Every change writes the patch first, then notifies the engine. A drag sends a change on every GUI frame in which the value moves.
- Renderers read parameters every block, so a change is heard from the next block (E§6.3). The app adds no smoothing; any smoothing is per module.
- Edits made while stopped are kept and saved. Only structural edits (adding or removing a module or cable, New) recompile.
- A few controls are coupled to others, such as oscillator note/Hz mode and `key_cv` units; see the module files.

### 4.4 Readout refresh
| Readout | Refresh |
|---|---|
| Toolbar `DSP`, `xrun`, `api`, `loops` | Every GUI frame, paced to the display (about 60 Hz). `loops` is also refreshed on every cable or module change. Dashes in grey while stopped. |
| CV meters (every `cv` output) | Every frame. The text is the latest block mean (E§6.7), signed, with 2 decimals: `--` before the first reading, `nan`/`inf` when non-finite (the bar then holds). The fill is auto-ranged per port: a window [lo, hi] relaxes 2 % per frame toward the value and widens instantly to include it. Fill = (value − lo)/(hi − lo), or mid-scale on first sight and whenever hi − lo < 1e−6, so a steady value ends up at mid-scale. A port with no reading leaves its bar alone. While stopped, the last block's values stay on show. |
| Module displays (meters, scopes, sink rings, take status, file position) | Every frame. |
| Oscillator `out:` line | At most 10 times a second. |
| Sampler waveform | Only when the file or a marker changes. |

### 4.5 Wheel nudge
- Works on the parameter control under the pointer (no focus needed), for ordinary parameter rows. Panels, buttons, path fields and device dropdowns do not respond. Two rows that hold several controls send the nudge to the wrong parameter (see flags).
- **Float**: the step is the display precision p = 10^(−decimals) scaled up by the largest power of ten that keeps it at or under 1 % of the range (never below p). Shift multiplies it by 10 and Ctrl by 0.1. The result is clamped to the range and rounded to the finer of p and the step. Examples: 100 Hz on a 20–20000 `%.0f` field; 0.01 on a 0–1 `%.2f` field. Without a decimal field in the format, the step is 1 % of the range.
- **Int**: ±1, ±10 with Shift; Ctrl stays at ±1. Clamped.
- **Dropdown**: next or previous option, stopping at the ends (no wrap). **Checkbox**: wheel up = on, down = off.
- A control with no range does not respond. A value typed out of range jumps back inside the range on the first notch.

## 5. Persistence outside the patch
| Store | Location | Contents |
|---|---|---|
| Settings file | The path in `PYSYNTHRACK_SETTINGS` if set; otherwise `<config>/PySynthRack/settings.json`, where `<config>` is `%APPDATA%` (Windows), else `$XDG_CONFIG_HOME`, else `~/.config` | One key: `buffer_size` (integer, frames). Read once at startup. Written as indented JSON with sorted keys, via a temporary file and a replace, every time the Buffer slider moves. Unknown keys read at startup are written back unchanged. A missing, corrupt or non-object file counts as empty; a failed write is printed to the console and ignored. |
| Crash folder | `~/.pysynthrack/crashes/` (home = `USERPROFILE` on Windows) | Load reports, crash reports, the startup log (§6). |
| Recordings folder | `<Music>/PySynthRack/`, or `PYSYNTHRACK_RECORDINGS_DIR` | Where `disk_writer` takes with relative paths land (see its module file). |

- **In the patch file, not in settings**: node positions, zoom and window size and position (`ui.node_positions`, `ui.zoom`, `ui.window`; schema in E§2). They are captured only at save, and restored on Open.
- Window size is always restored, at least 320 × 240. Position is restored only where the desktop bounds can be read (Windows); there, the size is also capped at the desktop and the position clamped so the whole window lies inside the virtual desktop. Elsewhere, the window stays where it is.
- Maximised state is not captured, so a maximised window comes back as an ordinary window of the same size.
- **Stored nowhere**: the last or recent patch, the canvas pan, the selection, the window state between launches, and an armed Learn.

## 6. Errors
The app never shows an error dialog. Errors reach the user as status-line text, console text, or files in the crash folder.

| Case | What the user sees | File |
|---|---|---|
| Dead cables on load | Status tail `- N dead cable(s) dropped (list in <path>)`, or `(see console)` if the report cannot be written. The list also goes to the console (E§2.1). | `load_<YYYY-MM-DD_HH-MM-SS>_<stem>.txt`: patch path, time, one line per dropped cable, and advice that saving now drops them. |
| Open, save, start or recompile fails | `Open failed:` / `Save failed:` / `Audio start failed:` / `Recompile failed: <error>`, plus a traceback on the console. A failed Open has already cleared the canvas, but the previous patch stays loaded (see flags). | — |
| Engine render error | All output goes silent until the next compile (E§6.8). **The GUI shows nothing**; a line goes to the console only. | `crash_<YYYY-MM-DD_HH-MM-SS>_audio_callback.txt`, at most once per compile. |
| Fatal GUI error | The app exits with code 1. The console shows `[pysynthrack] Fatal error: <Type>: <message>` and the report path. | `crash_<…>_gui.txt` |
| Uncaught error on a background thread or in a destructor | Nothing in the window; a short report goes to the console, and the app carries on. | `crash_<…>_uncaught.txt` |
| Error escaping the packaged entry point | Exit code 1. | `crash_<…>_entry.txt`, or `crash_<YYYYMMDD_HHMMSS>_<source>_emergency.txt` if the report writer itself fails |
| Every launch through the packaged entry point (the exe, or `packaging/entry.py`) | — | `_last_startup.txt`, rewritten each launch: time, Python, executable, arguments, and a timestamped checkpoint before and after each native-library import and the main call. The last line shows how far startup got. |

- Crash reports are structured plain text: the exception type and message, the traceback with source context and frame locals, the cause/context chain, and an environment block (Python version, platform, executable, working folder, process id, arguments). The format is not a contract.
- Any non-alphanumeric character in `<stem>` or `<source>` becomes `_`. If no file can be written, the console is the only fallback.

## 7. Entry points

| Entry | Effect |
|---|---|
| `python -m pysynthrack [options]`, or the console script `pysynthrack` | Same main. The mode is chosen in this order: `--render` (offline file), then `--cli` (headless play), otherwise the GUI. If the GUI toolkit cannot be imported, a hint is printed and the app falls back to headless play with the same options. |
| `packaging/entry.py` | The packaged executable's entry. Same as above, plus the startup log and an outer crash catch (§6). |

| Option | Meaning |
|---|---|
| `--cli` | Headless play: load the patch, print its modules and cables (plus `warning: dropped dead cable: …` lines), print the backend and rate, then play at 44100 Hz with a 512-frame block. The saved buffer size is not used. Plays until Enter, or `--seconds`, or Ctrl+C; if stdin is closed, until Ctrl+C. |
| `--patch PATH` | The patch for `--cli` / `--render`; default `examples/hello_sine.json`. **Ignored by the GUI**, which always auto-loads the default. |
| `--seconds N` | With `--cli`, stop after N s. With `--render`, the file length (required, > 0). Ignored by the GUI. |
| `--render OUT.wav` | Offline render to 16-bit WAV with no audio device (E§6.9). Always uses the reference backend. |
| `--mono` | With `--render` only: write the mean of L and R. |
| `--backend numpy\|pyo` | Force a backend (E§7). Sets `PYSYNTHRACK_BACKEND` for this run. `--render` refuses `pyo`. |
| `-h`, `--help` | Usage. |

| Exit code | `--cli` | `--render` |
|---|---|---|
| 0 | Played and stopped | File written |
| 2 | Patch file not found | Patch file not found |
| 3 | No usable backend | `--backend pyo` requested |
| 4 | Audio failed to start | Patch failed to compile |
| 5 | — | `--seconds` missing or ≤ 0, output folder missing, or write error |

A patch that fails to parse ends the CLI with an uncaught error (exit code 1). The GUI returns 0, or 1 after a fatal error.

| Environment variable | Effect |
|---|---|
| `PYSYNTHRACK_BACKEND` | `numpy` or `pyo`. Any other value, or a backend that is not installed, makes startup fail: a GUI crash report, or a CLI error. |
| `PYSYNTHRACK_SETTINGS` | Explicit settings-file path (§5). |
| `PYSYNTHRACK_RECORDINGS_DIR` | Recordings folder (§5). |
| `PYSYNTHRACK_CRASH_TEST` | Debug only: the GUI raises after N frames (1 if the value is not an integer), to exercise the crash path. |
| `APPDATA`, `XDG_CONFIG_HOME` | Settings location (§5). |

| Install extra | Adds | Without it |
|---|---|---|
| (core) | The engine and audio I/O (numeric libraries plus the PortAudio binding); Python ≥ 3.10 | — |
| `gui` | The node-editor GUI (DearPyGui) | `python -m pysynthrack` falls back to headless play |
| `midi` | Hardware MIDI for `midi_input` (mido + python-rtmidi) | `midi_input` finds no devices; everything else works |
| `media` | A bundled ffmpeg, so media players decode mp3, flac, ogg, m4a, aac and wma, plus the audio of mp4, m4v, mov, mkv, webm and avi | WAV only, unless a system ffmpeg is on PATH |
| `pyo` | The parked alternative backend (E§7) | — |
| `all` | gui + midi + media (not pyo) | — |
| `dev` | Test and lint tools | — |

## 8. Packaging and resources
| Resource | Notes |
|---|---|
| `packaging/icon.ico` | Window and taskbar icon (small and large) and the executable's icon. Sizes 16, 24, 32, 48, 64, 128 and 256 px. Optional at runtime. `icon.png` (256 px) and `icon_source.png` are its sources. |
| `examples/*.json` | 168 example patches. `hello_sine.json` (a sine into a speaker, with no `ui` block) loads at startup, and the Open and Save dialogs start in this folder. |
| `examples/irs/`, `examples/samples/` | Generator scripts for licence-free synthetic WAVs: `room`, `hall` and `plate` impulse responses (44.1 kHz stereo); `breaks`, `marimba_c4` and `pad_c4` samples. The WAVs are not version-controlled. Patches that use them load and run silent or dry until the scripts are run. |
| Windows executable `PySynthRack.exe` | One self-extracting file, windowed (no console). It contains the runtime and every module, the numeric and audio libraries with the PortAudio DLL, the GUI toolkit's native library, the MIDI libraries and the ffmpeg binary when installed at build time, the whole `examples` folder (with the generated WAVs only if they were made before the build) and the icon. The `pyo` backend is excluded. At launch it extracts to a temporary folder and reads its examples from there. |
| `PySynthRack-cli.exe` | The same build with a console, for debugging. It does not carry the icon file or ffmpeg. |
| Build | The build first checks that every runtime library (numeric, audio, GUI, MIDI) is installed in the build environment, so none is silently left out. `start.cmd` is a local developer launcher, not part of the product. |

## Reconstruction notes
- Toolkit gestures (pins, box select, pan, minimap, typed entry, file dialogs) are listed so the reference can be understood. A port may use its own idioms, as long as the stored data stays compatible.
- Zoom is faked by scaling every font and multiplying node positions. A port with a real canvas zoom should scale only the canvas, but keep the file contract: positions stored at 100 %, factor 0.25–3.0 in `ui.zoom`.
- All display text is ASCII because the reference font draws nothing above U+00FF. A port with full fonts can drop that limit.
- Pins show no kind in the reference. Colour-coding audio, cv and gate pins, and refusing a mismatched drag before release, would be a free improvement.
- Patch files store only raw-key names (§3.4), never note-map keys. A port can therefore drive the note map from physical key positions, so the piano layout survives non-US keyboards, without breaking file compatibility.
- Wheel-step and auto-placement constants (1 %, 40-px grid, 12-px margin, 180 × 200 nominal node, cascade +220/+60 wrapping at 800/500) are reference choices, not file contract.
- Pinned by tests: zoom maths (clamp, ×1.1 inverse steps, positions saved at 100 %); one zoom step per physical press; buffer stops, snapping and junk → 512; settings path order, total reads and atomic writes; window-geometry clamping; placement clearance; wheel-step maths; Add-menu category order and sort; icon sizes; ASCII-only display strings; Learn bind, cancel and hand-over; raw-key fan-out and panic.
