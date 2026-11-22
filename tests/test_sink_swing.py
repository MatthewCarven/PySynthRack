"""The fill's swing, and the ring it wants (2026-11-22).

Matthew's drops: a buffered sink at buffer_size 2048, device_block 1024,
``buffers`` 2 (a 4096 ring), DirectSound, auto_govern on -- ``under 0 drop 3
late 0``, a click each, none at ``buffers`` 8. Measured on the laptop with
silent real streams: the main MME stream renders three 512 blocks back to
back (1536 frames land at once) and DirectSound pulls one or two 1024 blocks
at a time, so the fill swings by up to 3584 frames even with the stretch
ratio held at 1. A 4096 ring primed half full has 2048 of room above; the
governor's wander does the rest, and drop-oldest skips audio forward.

The ring now measures that swing on a level that never clips (+n per push,
-frames per callback), in half-second windows after the stream's first
second, and the node says when the ring holds less than twice it.
"""
from __future__ import annotations

from unittest import mock

import numpy as np
import pytest

import pysynthrack.audio.numpy_backend as nb
import pysynthrack.modules  # noqa: F401  (registers types)
from pysynthrack.audio.numpy_backend import _DeviceOutput
from pysynthrack.ui.buffer import format_sink_buffer
from tests.test_sink_open_fallback import FakeSD, _running, _sink_patch

SR = 44100

#: A late DirectSound pull: two bursts of three 512 renders land back to back
#: (3072 frames), then three 1024 pulls take them -- the level spans 3072.
LATE_PULL = "PPPPPP" + "QQQ"


@pytest.fixture
def fake_sd(monkeypatch):
    sd = FakeSD()
    monkeypatch.setattr(nb, "sd", sd)
    return sd


def _ring(buffers, block=2048, device_block=1024):
    d = _DeviceOutput("X", SR, block, max_blocks=buffers, device_block=device_block,
                      prime=True)
    d._prime_half()
    return d


class _Clock:
    """A stand-in for the ring's perf_counter that only moves when told."""

    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t


def _drive(d, pattern, cycles, push=512, pull=1024, clock=None, tick="Q"):
    """Run ``pattern`` (P = one render's push, Q = one device callback)
    ``cycles`` times through the real push / callback. With ``clock``, each
    event of kind ``tick`` advances it by its own length (the other kind
    lands in bursts between them)."""
    out = np.zeros((pull, 2), np.float32)
    blk = np.zeros((push, 2), np.float32)
    for _ in range(cycles):
        for c in pattern:
            if clock is not None and c == tick:
                clock.t += (push if c == "P" else pull) / SR
            if c == "P":
                d.push(blk)
            else:
                d._callback(out, pull, None, None)


def _span(pattern, push=512, pull=1024):
    """How far the level moves over one cycle of ``pattern``."""
    lv = [0]
    for c in pattern:
        lv.append(lv[-1] + (push if c == "P" else -pull))
    return max(lv) - min(lv)


class TestTheSwing:
    def test_it_measures_the_pattern(self):
        d = _ring(8)
        _drive(d, LATE_PULL, 60)                 # ~4 s of pulls
        assert _span(LATE_PULL) == 3072
        assert d.swing() == 3072

    def test_nothing_until_the_first_second_has_passed(self):
        d = _ring(8)
        _drive(d, LATE_PULL, 14)                 # 43008 pulled: under a second
        assert d.swing() == 0

    def test_the_start_up_fill_is_not_counted_but_a_later_burst_is(self):
        d = _ring(32)
        _drive(d, "P" * 24 + "Q" * 12, 1)        # a start-up burst: 12288
        _drive(d, LATE_PULL, 60)
        assert d.swing() == 3072
        _drive(d, "P" * 24 + "Q" * 12, 1)        # the same burst, later
        _drive(d, LATE_PULL, 10)
        assert d.swing() == 12288

    def test_a_ring_too_small_for_it_still_measures_it(self):
        d = _ring(2, block=512, device_block=None)   # a 1024 ring
        _drive(d, LATE_PULL, 60)
        _q, cap, under, drops = d.telemetry()
        assert cap == 1024 and under > 0 and drops > 0
        assert d.swing() == 3072

    def test_a_window_with_a_hiccup_is_not_counted(self):
        """A freeze (both sides held up, then a catch-up burst each) would
        ask for a ring sized to ride it for good; its window is left out.
        The same burst with no gap before it counts, as above."""
        clock = _Clock()
        d = _ring(32)
        d._clock = clock
        _drive(d, LATE_PULL, 60, clock=clock)
        clock.t += 0.25                                  # the freeze
        _drive(d, "P" * 24 + "Q" * 12, 1, clock=clock)   # the catch-up
        _drive(d, LATE_PULL, 30, clock=clock)
        assert d.swing() == 3072

    def test_a_gap_a_big_device_block_always_has_is_no_hiccup(self):
        """Two 8192-frame pulls together every 372 ms, renders steady
        between them: four blocks, not 100 ms, is the line for a pull."""
        clock = _Clock()
        d = _ring(8, block=8192, device_block=None)
        d._clock = clock
        pattern = "P" * 32 + "QQ"                        # 16384 each way
        _drive(d, pattern, 12, pull=8192, clock=clock, tick="P")
        assert d.swing() == _span(pattern, pull=8192) == 16384

    def test_close_resets_it(self):
        d = _ring(8)
        _drive(d, LATE_PULL, 60)
        d.close()
        assert d.swing() == 0
        _drive(d, LATE_PULL, 14)                 # and the first second again
        assert d.swing() == 0


class TestWhatItWants:
    def test_matthews_4096_ring_wants_three_buffers_of_2048(self):
        d = _ring(2)
        _drive(d, LATE_PULL, 60)
        assert d.telemetry()[1] == 4096
        assert d.wanted_blocks() == 3            # 2 x 3072 = 6144

    @pytest.mark.parametrize("buffers", [3, 8])
    def test_a_ring_holding_twice_the_swing_wants_nothing(self, buffers):
        d = _ring(buffers)
        _drive(d, LATE_PULL, 60)
        assert d.wanted_blocks() is None

    def test_nothing_measured_wants_nothing(self):
        assert _ring(2).wanted_blocks() is None

    def test_the_pattern_drops_in_the_short_ring_and_not_in_the_wanted_one(self):
        short, wanted = _ring(2), _ring(3)
        _drive(short, LATE_PULL, 60)
        _drive(wanted, LATE_PULL, 60)
        assert short.telemetry()[3] >= 1                 # drop-oldest fired
        assert wanted.telemetry()[2:] == (0, 0)          # no under, no drop

    def test_it_counts_in_ring_blocks(self):
        d = _ring(4, block=512, device_block=None)       # 2048 ring of 512s
        _drive(d, LATE_PULL, 60)
        assert d.wanted_blocks() == 12                   # 6144 / 512


class TestTheBackend:
    def test_it_hands_each_sink_its_swing_and_wanted_count(self, fake_sd):
        p, s = _sink_patch(buffer_size=2048, device_block=1024, buffers=2)
        b = _running(p)
        (_k, d), = b._device_outputs.items()
        assert b.snapshot_sink_swing() == {s.id: (0, None)}
        _drive(d, LATE_PULL, 60)
        assert b.snapshot_sink_swing() == {s.id: (3072, 3)}

    def test_no_stream_no_entry(self):
        p, _s = _sink_patch(buffer_size=2048)
        b = nb.NumpyBackend(sample_rate=SR, block_size=512)
        b.compile(p)
        assert b.snapshot_sink_swing() == {}


class TestTheReadout:
    ENTRY = (1795, 4096, 0, 3)
    BASE = "buffer 44% (1795/4096)  under 0  drop 3"

    def test_a_short_ring_gets_a_last_line(self):
        text = format_sink_buffer(self.ENTRY, None, SR, 0, (3584, 4))
        assert text.splitlines()[-1] == "ring short: swing 81.3 ms - try buffers 4"

    def test_without_a_rate_it_counts_samples(self):
        assert format_sink_buffer(self.ENTRY, swing=(3584, 4)) == (
            self.BASE + "\nring short: swing 3584 - try buffers 4"
        )

    def test_past_the_slider_it_says_raise_buffer_size(self):
        assert format_sink_buffer(self.ENTRY, swing=(70000, 69)).endswith(
            "ring short: swing 70000 - raise buffer_size"
        )

    @pytest.mark.parametrize("swing", [None, (3584, None), (0, None)])
    def test_a_ring_that_holds_it_reads_as_before(self, swing):
        assert format_sink_buffer(self.ENTRY, swing=swing) == self.BASE

    def test_idle_stays_idle(self):
        assert format_sink_buffer(None, swing=(3584, 4)) == "buffer: idle"

    def test_it_is_ascii(self):
        format_sink_buffer(self.ENTRY, None, SR, 2, (3584, 4)).encode("ascii")

    def test_the_node_shows_it(self, fake_sd, monkeypatch):
        pytest.importorskip("dearpygui.dearpygui")
        import pysynthrack.ui.app as app_mod
        monkeypatch.setenv("PYSYNTHRACK_BACKEND", "numpy")
        dpg = mock.MagicMock()
        monkeypatch.setattr(app_mod, "dpg", dpg)
        p, s = _sink_patch(buffer_size=2048, device_block=1024, buffers=2)
        b = _running(p)
        app = app_mod.App()
        app.backend, app.patch = b, b._patch
        app._sink_buffer_labels = {s.id: "lbl"}
        app._update_sink_buffers()
        assert "ring short" not in dpg.set_value.call_args_list[-1].args[1]
        (_k, d), = b._device_outputs.items()
        _drive(d, LATE_PULL, 60)
        app._update_sink_buffers()
        text = dpg.set_value.call_args_list[-1].args[1]
        assert text.splitlines()[-1] == "ring short: swing 69.7 ms - try buffers 3"
