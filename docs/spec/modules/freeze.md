# `freeze` — Freeze
> Spectral freeze: a gate edge captures the input's spectrum and holds it as a seamless, stationary pad; the dry passes alongside.

| Property | Value |
|---|---|
| Category | Effects |
| Reference class | `Freeze` — `src/pysynthrack/modules/freeze.py` |
| Reference renderer | `_render_freeze` — `src/pysynthrack/audio/renderers/spectral.py` |
| Polyphony | Mono: voice buffers on `in` and `freeze` are summed (a gate reads high while any row is high); `pitch_cv` and `width_cv` use the mean over all rows and the block; inputs collapse independently |
| Channels | Mono in → `out` (mono) and `out_l` / `out_r` (stereo hold; identical to `out` until a hold is widened) |
| Latency | Dry: none. Hold: starts at the gate edge — except `size` 32768 / 65536, where everything the hold does follows the gate 2048 / 4096 samples (46 / 93 ms at 44.1 kHz) late |
| External resources | None |

## What it does
At a rising edge of the freeze gate it takes the last `size + size/4` samples
of the input, measures the partials present (true frequency and level), and
re-synthesises that spectrum indefinitely: a chord becomes a stationary pad
with no loop seam and no rhythm. A steady sine freezes to the same sine at
the same level, in phase with the live input. The dry keeps passing at `dry`
— the hold is played over, never ducks the input (hence `dry` + `level`, not
a mix). `smear` turns the coherent hold into a random-phase wash, `pitch`
transposes it, `width` opens it into stereo, `decay` lets it fade by itself,
`latch` makes the gate a toggle.

## Inputs
| Port | Kind | Meaning, range & units | When unpatched |
|---|---|---|---|
| `in` | audio | The source. | All outputs silence, and all state (history, holds) is discarded. |
| `freeze` | gate | Momentary: rising edge captures a new hold, high sustains it, the fall releases. With `latch`: each rising edge toggles. OR-ed with the `freeze` tickbox. | Only the tickbox engages a hold. |
| `pitch_cv` | cv | Transposes the hold: `ratio = 2^clip(pitch/12 + pitch_cv_depth · cv, −4, +4)`, cv = block mean (non-finite → 0). | `pitch` alone. |
| `width_cv` | cv | `width_eff = clamp(width + width_cv_depth · cv, 0, 1)`, cv = block mean (non-finite → 0). | `width` alone. |

## Outputs
| Port | Kind | What it carries (range & units) |
|---|---|---|
| `out` | audio | `in · dry + hold · level`; never affected by `width`. |
| `out_l` | audio | `in · dry + hold_L · level`. |
| `out_r` | audio | `in · dry + hold_R · level`. Both are exactly `out` while no sounding hold has been widened. |

## Parameters
| Key | Type | Default | Range / options | Unit | What it does |
|---|---|---|---|---|---|
| `size` | int | `4096` | `1024`, `2048`, `4096`, `8192`, `16384`, `32768`, `65536`; any other value → `4096` | samples | Analysis window — the resolution knob. Bigger = a longer moment (4096 = 93 ms, 32768 = 743 ms, 65536 = 1.49 s at 44.1 kHz) and cleaner close harmony; partials closer than about 3 bins (3·fs/`size` Hz: 32 Hz at 4096) merge into one. |
| `freeze` | bool | `false` | `false`, `true` | — | Panel hold: forces the gate high, over the cable and the latch. |
| `latch` | bool | `false` | `false`, `true` | — | Gate rising edges toggle the hold instead of holding it while high. |
| `smear` | float | `0.0` | 0…1 (engine clamps) | — | 0 = coherent hold; 1 = fresh random phases every synthesis frame — the classic wash, ~5 dB quieter (`level` is the makeup). |
| `pitch` | float | `0.0` | UI −24…24; engine limits the total transposition (with `pitch_cv`) to ±48 | st | Transposes the hold: exact frequency, unity level. |
| `pitch_cv_depth` | float | `1.0` | UI 0…4; engine unclamped | octaves per CV unit | Scales `pitch_cv`. |
| `level` | float | `0.7` | UI 0…1; engine floors at 0, no ceiling | — | Level of the hold. |
| `dry` | float | `1.0` | UI 0…1; engine floors at 0, no ceiling | — | Level of the live input. |
| `fade` | float | `60.0` | UI 1…2000; engine: round(`fade`·fs/1000) samples, minimum 1 | ms | Linear rise at capture, fall at release, crossfade on a re-freeze. |
| `seed` | int | `1` | UI 0…999999; engine uses \|seed\| | — | Seed of the smear's random phases (same seed → same wash). |
| `width` | float | `0.0` | 0…1 (engine clamps; non-finite → 0) | — | Stereo scatter of the hold on `out_l` / `out_r`. 0 = mono. |
| `width_cv_depth` | float | `1.0` | UI 0…4; engine unclamped (non-finite → 0) | width per CV unit | Scales `width_cv`. |
| `decay` | float | `0.0` | UI 0…60; engine: ≤ 0 or non-finite = forever | s | Self-fade: the hold falls 60 dB in `decay` seconds. 0 = holds forever. |

## Behaviour
**The gate row.** Per sample: the cable (high > 0.5) → if `latch`, toggled
at each cable rising edge (the toggle state carries across blocks; two edges
inside one block = on, then off) → if the tickbox is set, all high. A hold
engages at each rising edge of this row and releases at its fall.
- Turning `latch` on mid-hold adopts the current state (no release; the hold
  then outlives the cable's fall until the next rising edge). Turning it off
  hands control back to the cable (releasing through `fade` if it is low).
  The latch keeps toggling underneath the tickbox; unticking returns to it.

**Capture and layers.**
- Each rising edge captures a new layer from the `size + size/4` input
  samples before the edge sample. The history starts silent, so an edge in
  the first such span (or the tickbox set from the start) holds (partly)
  silence.
- A layer rises linearly from 0 over `fade`, holds while the row is high,
  then falls linearly over `fade` from its current level; once silent and
  released it is discarded.
- A new edge while layers sound forces every older layer into release from
  its current level at that sample, so old and new holds crossfade (no
  click). At most 4 layers: a further edge discards the oldest at once.
- With no layer alive and no capture pending: every output is `in · dry` —
  at `dry` exactly 1, the input itself, bit-exact.

**Staged birth (`size` 32768 and 65536).** The capture is taken at the real
edge, but the layer is born 2048 / 4096 samples later, and every layer hears
the gate row that many samples late (rise, release, crossfades, latch, a tap
shorter than the delay — all the undelayed behaviour, shifted). The hold is
still the input's in-phase continuation; the dry is never delayed.

**Pitch.** The ratio (block rate) changes the playback rate of the
stationary hold: every partial × ratio, level unchanged. Content that would
land above Nyquist is removed when transposing up (no aliasing). A ratio
change takes effect at the block boundary with a continuous read (no click).

**Smear.** Each synthesis frame's bin phases get `smear · u`, u uniform in
[−π, π), from a generator seeded by (|`seed`|, frame index) — reproducible.

**Width.** The channels are the mono hold with each partial's phase rotated
`+width·π/4` (L) and `−width·π/4` (R), the sign alternating from one partial
(spectral-peak region) to the next, fixed at capture. Each channel keeps
every partial's level; corr(L, R) = cos(width·π/2); (L + R)/2 = the mono hold
× cos(width·π/4) (−3 dB at 1), with no partial cancelled. A lone sine is only
phase-shifted. Width changes (knob or CV) are applied as frames are made,
one window ahead of the read, so they crossfade in over `size` samples —
never a step; back at 0 the channels melt into the mono until `out_l` /
`out_r` equal `out` again. The smear jitter is shared by both channels.

**Decay.** Layer gain `10^(−3t/decay)`, t = time since the layer's birth, on
top of its fade envelope; a layer below −90 dB is discarded even while the
gate is high. A re-freeze starts the new layer at full. Changing `decay`
mid-hold continues from the current level at the new rate; setting 0
mid-fall holds the level where it is.

**Timing and resets.** All parameters and CVs are read once per block.
Bit-exact at any block size. A `size` change cuts every hold at once (no
fade) and restarts the history; unpatching `in` discards everything.

## Node UI
Standard controls: a `size` dropdown labelled "size (fft)" (stores an
integer, snapped to the list), checkboxes "freeze (or gate)" and "latch
(gate toggles)", sliders `smear`, `level`, `dry` and "width (stereo,
out_l/r)", drag fields `pitch` (st), `pitch_cv_depth` (oct/unit), `fade`
(ms), `seed` (integer), `width_cv_depth` (width/unit) and "decay (0 =
forever)" (s).

## Persistence
All parameters above are saved (`size` as an integer). History, layers,
latch state and pending captures are runtime-only — a hold does not survive
a reload.

## Reconstruction notes
- Reference: phase-vocoder freeze (two Hann frames a hop of `size`/4 apart,
  true frequencies from the phase advance, Laroche–Dolson identity phase
  locking to peaks within 120 dB of the loudest bin, Hann resynthesis at 75 %
  overlap); pitch = a linearly interpolated variable-rate read of that stream.
  The smear draws come from a PCG64 generator keyed by (seed, frame).
- Pinned by tests: a 441.3 Hz sine holds at 441.3 ± 0.5 Hz and unity
  amplitude to 5 s after its input stops; C-E-G holds within 10 % at 4096;
  `pitch` ±12 / +7 exact within 0.2 %; `pitch_cv` +1 at depth 1 = `pitch`
  +12, bit-exact; a 1e6 `pitch_cv` = the +48 st ceiling; NaN CVs =
  unpatched; half level at half the fade; `width` 0 → three identical
  outputs; `width_cv` +0.5 at depth 1 = `width` +0.5, bit-exact; latch,
  decay and both staged births bit-exact at 64 / 512 / 1000.
