import json
import tempfile
import unittest
from pathlib import Path

from checker_contrast import frame_texture
from replay_boox_logs import button_refresh, mode_change, ui_refresh


UPDATE = "SDM : marker[42] waveform_mode = 2, update_mode = 1, Rect[0 0 1648 824], flags = 20"


class ArchivedLogs(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)

    def log(self, *entries):
        lines = [f"{epoch} 1 2 I {message}\n" for epoch, message in entries]
        (self.root / "raw-logcat-epoch.txt").write_text("".join(lines), encoding="utf-8")

    def markers(self, mode="Speed"):
        selection = {"event": "BOOX_MODE_SELECT_CONFIRMED", "mode": mode, "device_epoch": 8}
        tap = {"event": "BOOX_FULL_REFRESH_UI_TAP", "mode": "Speed", "device_epoch": 10}
        (self.root / "markers.jsonl").write_text(json.dumps(selection) + "\n" + json.dumps(tap), encoding="utf-8")

    def test_ui_matches_only_in_window_and_keeps_ambiguity(self):
        self.markers()
        self.log((9.9, UPDATE), (10.1, UPDATE.replace("flags = 20", "flags = 1000")),
                 (10.12, "kernel: update_marker[42]"), (10.13, "kernel: [CMD_TCON_UI_MODE_SET]"),
                 (10.8, UPDATE), (11.6, UPDATE))
        result, = ui_refresh(self.root)
        self.assertEqual(result["matches"], 2)
        self.assertEqual(result["first"]["flags"], "0x1000")
        self.assertTrue(result["markerEcho"])
        self.assertEqual(result["nearbyCommand"], "UI_MODE_SET")
        self.assertEqual(result["latencyMs"], 100)

    def test_no_match_is_not_a_success(self):
        self.markers()
        self.log((10.2, UPDATE.replace("SDM", "Other")), (12.0, UPDATE))
        result, = ui_refresh(self.root)
        self.assertIsNone(result["first"])
        self.markers("Regal")
        with self.assertRaises(ValueError):
            ui_refresh(self.root)

    def test_button_timing_uses_action_and_distinct_marker(self):
        self.log((2.1, "key: onKeyDown  KeyEvent"), (2.2, "key: onKeyUp  KeyEvent"),
                 (2.6, "key: processAction. action: REFRESH_SCREEN"), (2.611, UPDATE),
                 (2.62, "kernel: update_marker[43]"))
        result = button_refresh(self.root)
        self.assertEqual((result["pressMs"], result["latencyMs"]), (100, 11))
        self.assertEqual(result["first"]["flags"], "0x20")
        self.assertFalse(result["markerEcho"])

    def test_mode_uses_local_inputs_without_exposing_values(self):
        capture = {"from": "HD", "to": "Speed", "label": "test", "directory": "obsolete",
                   "modesBefore": [{"name": "HD", "selected": True}],
                   "modesAfter": [{"name": "Speed", "selected": True}]}
        (self.root / "capture.json").write_text(json.dumps(capture), encoding="utf-8")
        for prefix in ("before", "after"):
            for namespace in ("system", "secure", "global"):
                path = self.root / f"{prefix}-settings-{namespace}.txt"
                path.write_text("private=value=one\n", encoding="utf-8")
            (self.root / f"{prefix}-getprop.txt").write_text(f"[private]: [{prefix}]\n", encoding="utf-8")
        self.log((1.0, "BOOX_MODE_DIFF: BEGIN_test"), (1.5, "kernel: set a2_mode_new[1]"),
                 (2.0, "BOOX_MODE_DIFF: AFTER_test"), (2.2, "kernel: CMD_TCON_DEBOUNCE_THRESHOLD data[0x20]"),
                 (2.4, UPDATE))
        result = mode_change(self.root)
        self.assertNotIn("private", json.dumps(result))
        self.assertEqual((result["settingsChanges"], result["propertyChanges"]), (0, 1))
        self.assertEqual((result["debounceThreshold"], result["a2Mode"]), (32, 1))
        self.assertEqual(result["updates"], [])
        (self.root / "before-getprop.txt").write_text("", encoding="utf-8")
        with self.assertRaises(ValueError):
            mode_change(self.root)

    def test_fixed_grid_has_no_edges_between_rows(self):
        self.assertEqual(frame_texture(lambda point: point[0] // 5 - 23),
                         {"meanGreen": 27.5, "meanAbsDeltaX5": 1.0})
        self.assertEqual(frame_texture(lambda point: point[1] // 4)["meanAbsDeltaX5"], 0)
