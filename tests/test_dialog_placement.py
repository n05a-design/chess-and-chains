"""Dialogs keep their action row above the taskbar on small screens (E07B, stage A)."""
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at http://mozilla.org/MPL/2.0/.

import re
import unittest

from glide_shell.window_geometry import SCREEN_RESERVE

from chess_and_chains.ui.dialogs import TITLE_BAR, place_dialog


class _Window:
    """The part of a Tk window that dialog placement reads and writes."""

    def __init__(self, screen, rect=(0, 0, 100, 100), dpi=96, viewable=True, request=(300, 200)):
        self.screen, self.rect, self.dpi = screen, rect, dpi
        self.viewable, self.request, self.applied = viewable, request, None

    def update_idletasks(self):
        pass

    def winfo_reqwidth(self):
        return self.request[0]

    def winfo_reqheight(self):
        return self.request[1]

    def winfo_viewable(self):
        return self.viewable

    def winfo_rootx(self):
        return self.rect[0]

    def winfo_rooty(self):
        return self.rect[1]

    def winfo_width(self):
        return self.rect[2]

    def winfo_height(self):
        return self.rect[3]

    def winfo_vrootx(self):
        return 0

    winfo_vrooty = winfo_vrootx

    def winfo_screenwidth(self):
        return self.screen[0]

    def winfo_screenheight(self):
        return self.screen[1]

    def winfo_fpixels(self, _distance):
        return self.dpi

    def maxsize(self):
        return self.screen

    def geometry(self, value):
        self.applied = value


def _placed(screen, preferred=None, **parent):
    dialog = _Window(screen)
    place_dialog(dialog, _Window(screen, **parent), preferred)
    return dialog.applied


def _numbers(geometry):
    return tuple(int(value) for value in re.findall(r"-?\d+", geometry))


class DialogPlacementTests(unittest.TestCase):
    def test_tall_dialog_stays_above_the_taskbar(self):
        for screen in ((1280, 720), (1366, 768), (1024, 600)):
            with self.subTest(screen=screen):
                width, height, x, y = _numbers(_placed(screen, (980, 780), rect=(0, 0, *screen)))
                self.assertEqual(height, screen[1] - SCREEN_RESERVE)
                self.assertGreaterEqual(y, 0)
                self.assertLessEqual(y + TITLE_BAR + height, screen[1] - (SCREEN_RESERVE - TITLE_BAR))
                self.assertLessEqual(x + width, screen[0])

    def test_reserve_follows_the_display_scale(self):
        _width, height, _x, y = _numbers(_placed((1920, 1080), (980, 1000), rect=(0, 0, 1920, 1080), dpi=144))
        self.assertEqual(height, 1080 - SCREEN_RESERVE * 3 // 2)
        self.assertEqual(y, 0)

    def test_dialog_that_fits_keeps_its_size_and_centre(self):
        geometry = _placed((1920, 1080), (980, 680), rect=(400, 200, 1100, 700))
        self.assertEqual(_numbers(geometry), (980, 680, 460, 210))

    def test_owner_at_the_lower_edge_does_not_push_the_dialog_out(self):
        _width, height, _x, y = _numbers(_placed((1280, 720), (560, 460), rect=(100, 500, 800, 200)))
        self.assertLessEqual(y + TITLE_BAR + height, 720 - (SCREEN_RESERVE - TITLE_BAR))

    def test_natural_size_dialog_receives_a_position_only(self):
        self.assertRegex(_placed((1280, 720), rect=(100, 100, 800, 500)), r"^\+\d+\+\d+$")

    def test_hidden_owner_still_bounds_the_preferred_size(self):
        self.assertEqual(_placed((1280, 720), (980, 780), viewable=False), f"980x{720 - SCREEN_RESERVE}")

    def test_owner_on_another_monitor_keeps_the_dialog_there(self):
        dialog = _Window((1280, 720))
        dialog.maxsize = lambda: (3840, 1440)
        place_dialog(dialog, _Window((1280, 720), rect=(1500, 100, 1200, 1000)), (980, 780))
        self.assertEqual(_numbers(dialog.applied), (980, 780, 1610, 210))


if __name__ == "__main__":
    unittest.main()
