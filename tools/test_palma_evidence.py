import hashlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from checker_contrast import contrast, projection
from palma_camera_suite import PROFILES, verified_apk
from palma_corrective_overlay_suite import planned_records as corrective_plan
from palma_epd_test import RunSpec, parse_run
from palma_evidence import overlay_evidence, read_hierarchy, review_window, seed_errors
from palma_next_phase_suite import BooxUi, overlay_record, planned_records, restore_modes, show_slate
from palma_short_camera_suite import overlay_specs, planned_records as short_plan
from palma_snapshot import archive_fields, capture, compare, kernel_fields, properties


HOST = "r006-sample"


def trace(mode="t0", camera=True):
    lines = [
        "08-20 23:35:59.893 QUIET_HOLD_END",
        f"08-20 23:36:00.674 AUTOMATION_HOST_BEGIN_{HOST}",
        f"08-20 23:36:01.000 AUTOMATION_REQUEST hostRunId={HOST} experiment=overlay-scrub overlayPresentation={mode}",
    ]
    if camera:
        lines.extend(["08-20 23:36:02.000 PRECONDITION_BEGIN checkerMs=600 baselineMs=800",
                      "08-20 23:36:03.000 PRECONDITION_END"])
    lines.extend([f"08-20 23:36:03.010 RUN_BEGIN source=automation:{HOST} parameters=2 bands; black 50 ms; "
                  "white 50 ms; safety 0 ms; settle 500 ms; quiet 5000 ms; repeats 1; duplicates 1;",
                  f"08-20 23:36:03.020 OVERLAY_START run=abc realWait=false presentation={mode} sequence=SCRUB",
                  f"08-20 23:36:03.030 OVERLAY_ADDED presentation={mode}"])
    for band in (1, 2):
        for phase in ("black", "white"):
            event = f"I/OVERLAY_STATE band={band}/2 state={phase.upper()}" if mode == "t2" else (
                f"OVERLAY_DRAW band={band}/2 phase={phase}")
            lines.append(f"08-20 23:36:04.000 {event} presentation={mode}")
        if mode != "t0":
            lines.append(f"08-20 23:36:05.000 I/OVERLAY_STATE band={band}/2 state=TRANSPARENT presentation={mode}")
    result = "overlay pipelined sweep complete" if mode == "t2" else "overlay sweep complete"
    lines.extend(["08-20 23:36:07.129 +500ms abc I/QUIET QUIET_HOLD_BEGIN durationMs=5000",
                  "08-20 23:36:12.141 +5512ms abc I/QUIET QUIET_HOLD_END durationMs=5000",
                  "08-20 23:36:12.180 OVERLAY_REMOVED", "08-20 23:36:12.190 RUN_END",
                  f"08-20 23:36:12.200 AUTOMATION_END hostRunId={HOST} result={result}",
                  f"08-20 23:36:12.300 AUTOMATION_HOST_END_{HOST}"])
    return "\n".join(lines)


def parse(raw, mode="t0", camera=True, timeout=False):
    spec = RunSpec("overlay-scrub", "sample", camera_mode=camera, overlay_presentation=mode, bands=2, quiet_ms=5000)
    parsed = parse_run(spec, HOST, raw, 12, timeout)
    parsed.update(hostMarkerMonotonic=110.0, markerRoundTripSeconds=0.1)
    return parsed, overlay_record(spec, parsed, 6)


class CameraTest(unittest.TestCase):
    def test_modes_and_stale_end(self):
        for mode in ("t0", "t1", "t2"):
            for camera in (True, False):
                parsed, row = parse(trace(mode, camera), mode, camera)
                self.assertEqual([], row["errors"])
                self.assertEqual(5.012, parsed["holdDurationSeconds"])
                self.assertEqual(16.455, review_window(parsed, 100)["startSeconds"])

    def test_device_clock_and_video_start(self):
        for hour in ("22", "23"):
            parsed, _ = parse(trace().replace("23:", hour + ":"))
            window = review_window(parsed, 100)
            self.assertEqual(21.467, window["endSeconds"])
            self.assertNotIn("videoStartSeconds", window)
            self.assertIn("align", window["basis"])
            with self.assertRaises(ValueError):
                review_window(parsed, 130)

    def test_lost_mode(self):
        raw = trace().replace("overlayPresentation=t0", "overlayPresentation=t2")
        parsed, row = parse(raw, "t2")
        self.assertEqual("t2", row["requestedPresentation"])
        self.assertEqual("t0", row["observedPresentation"])
        self.assertEqual("INVALID", row["physicalResult"])
        with self.assertRaises(ValueError):
            review_window(parsed, 100)

    def test_incomplete_or_ambiguous(self):
        for marker in ("OVERLAY_START", "OVERLAY_ADDED", "QUIET_HOLD_BEGIN", "QUIET_HOLD_END",
                       "RUN_END", "OVERLAY_REMOVED", "AUTOMATION_END", "AUTOMATION_HOST_END",
                       "PRECONDITION_BEGIN", "PRECONDITION_END"):
            for replacement in ("missing", marker + "\n" + marker):
                with self.subTest(marker=marker):
                    self.assertTrue(parse(trace().replace(marker, replacement))[1]["errors"])

    def test_rejection_failure_and_mixed_ids(self):
        for original, replacement in (("RUN_BEGIN", "AUTOMATION_REJECTED RUN_BEGIN"),
                                      ("RUN_BEGIN", "FATAL EXCEPTION RUN_BEGIN"),
                                      ("abc I/QUIET", "other I/QUIET"),
                                      ("12.141", "01.141"), ("07.129", "06.129"),
                                      ("overlay sweep complete", "cancelled"),
                                      ("black 50 ms", "black 31 ms"),
                                      ("band=2/2", "band=1/2"),
                                      ("HOST_END_r006-sample", "HOST_END_r006-sample2")):
            self.assertTrue(parse(trace().replace(original, replacement))[1]["errors"])
        self.assertTrue(parse(trace(), timeout=True)[1]["errors"])

    def test_missing_transparency(self):
        for mode in ("t1", "t2"):
            self.assertTrue(parse(trace(mode).replace("TRANSPARENT", "WHITE"), mode)[1]["errors"])

    def test_slate_identity_and_duration(self):
        spec = RunSpec("overlay-scrub", "sample", camera_mode=True, camera_index=6, camera_total=16,
                       camera_profile="SHORT CAMERA", quiet_ms=5000, bands=2)
        slate = (f"CAMERA_SLATE_BEGIN hostRunId={HOST} index=6 total=16 profile=SHORT CAMERA "
                 "experiment=overlay-scrub title=RUN 6 durationMs=2500")
        raw = trace().replace("PRECONDITION_BEGIN", slate + "\nPRECONDITION_BEGIN")
        self.assertFalse(overlay_evidence(raw, HOST, spec)["validationErrors"])
        for key in ("SHORT CAMERA", "2500", "index=6", "total=16"):
            self.assertTrue(overlay_evidence(raw.replace(key, "wrong"), HOST, spec)["validationErrors"])

    def test_duplicate_submissions_repeat_each_color(self):
        spec = RunSpec("overlay-scrub", "sample", camera_mode=True, quiet_ms=5000, bands=2, duplicates=2)
        raw = trace().replace("duplicates 1;", "duplicates 2;")
        doubled = "\n".join(line + "\n" + line if "OVERLAY_DRAW" in line else line for line in raw.splitlines())
        self.assertFalse(overlay_evidence(doubled, HOST, spec)["validationErrors"])
        self.assertTrue(overlay_evidence(raw, HOST, spec)["validationErrors"])
        wrong = doubled.replace("phase=white", "phase=black", 1)
        self.assertTrue(overlay_evidence(wrong, HOST, spec)["validationErrors"])

    def test_seed_boundaries(self):
        raw = """08-20 12:00:00.000 AUTOMATION_END hostRunId=slate
08-20 12:00:01.000 AUTOMATION_REQUEST hostRunId=test experiment=overlay-seed-hold
08-20 12:00:01.010 OVERLAY_START presentation=t0 sequence=GHOST_SEED
08-20 12:00:01.020 UNDERLAY_BACKGROUND_REQUEST moved=true
08-20 12:00:01.030 SEED_CHECKER_BEGIN
08-20 12:00:01.630 SEED_INVERSE_BEGIN
08-20 12:00:02.000 SEED_WHITE_HOLD_BEGIN durationMs=40000
08-20 12:00:14.000 BOOX_FULL_REFRESH mode=HD pass=1/3
08-20 12:00:17.100 SEED_EVALUATION_END_test_1
08-20 12:00:18.000 BOOX_FULL_REFRESH mode=HD pass=2/3
08-20 12:00:21.100 SEED_EVALUATION_END_test_2
08-20 12:00:22.000 BOOX_FULL_REFRESH mode=HD pass=3/3
08-20 12:00:27.100 SEED_EVALUATION_END_test_3
08-20 12:00:42.000 SEED_WHITE_HOLD_END durationMs=40000
08-20 12:00:42.010 OVERLAY_REMOVED
08-20 12:00:42.020 AUTOMATION_END hostRunId=test result=overlay ghost seed complete"""
        args = ("test", "HD", (3, 3, 5), 40000)
        self.assertFalse(seed_errors(raw, *args))
        for original, replacement in (("40000", "15000"), ("27.100", "24.000"), ("test_3", "other_3"),
                                      ("pass=2", "pass=1"), ("mode=HD", "mode=Regal")):
            self.assertTrue(seed_errors(raw.replace(original, replacement), *args))

    @patch("pathlib.Path.read_bytes", return_value=b"")
    def test_apk_gate(self, read):
        adb = Mock()
        digest = hashlib.sha256(b"").hexdigest()
        for response in (digest, "wrong", ""):
            adb.run.side_effect = ["Palma", "DEBUGGABLE", "package:/data/app/~~test/foo==/base.apk", response]
            if response == digest:
                self.assertEqual(digest.upper(), verified_apk(adb))
            else:
                with self.assertRaises(RuntimeError):
                    verified_apk(adb)

    def test_presets(self):
        self.assertEqual([7, 30, 94, 33, 37], [len(make()) for make in PROFILES.values()])
        for plan, count in [(short_plan(overlay_specs()), 16), (planned_records(), 43), (corrective_plan(), 10)]:
            self.assertEqual(len(plan), count)
            for row in plan:
                self.assertIsNone(row.get("observedPresentation"))
                self.assertEqual("PLANNED_NOT_RUN", row.get("physicalResult", row.get("physical_result")))

    def test_ui_dump_is_fresh_and_cleaned_on_failure(self):
        adb = Mock()
        adb.run.side_effect = ["", RuntimeError("dump failed"), "", "", ""]
        with self.assertRaises(RuntimeError):
            read_hierarchy(adb)
        calls = [call.args for call in adb.run.call_args_list]
        directory = calls[0][-1]
        self.assertTrue(directory.startswith("/data/local/tmp/palma-"))
        self.assertEqual(("shell", "rm", "-f", directory + "/tree.xml"), calls[2])
        self.assertEqual(("shell", "rmdir", directory), calls[3])
        self.assertFalse(any("cat" in args for args in calls))

    def test_ui_validation(self):
        for xml in ("", "<hierarchy/>", "<wrong/>", "<hierarchy>"):
            adb = Mock()
            adb.run.return_value = xml
            with self.assertRaises(ValueError):
                read_hierarchy(adb)
        adb = Mock()
        adb.run.return_value = "Physical size: 1080x1920"
        with self.assertRaises(RuntimeError):
            BooxUi(adb, None)

    def test_restore_both_even_if_first_fails(self):
        ui = Mock()
        ui.select_mode.side_effect = [ValueError("missing"), {}]
        errors = restore_modes(Mock(), ui, {"launcher": "Speed", "settings": "Regal"})
        self.assertEqual(1, len(errors))
        self.assertEqual("Regal", ui.select_mode.call_args.args[0])

    @patch("palma_next_phase_suite.time.monotonic_ns", return_value=123)
    @patch("palma_next_phase_suite.wait_for_log")
    def test_quoted_slate_and_duration(self, wait, clock):
        adb = Mock()
        wait.return_value = "CAMERA_SLATE_BEGIN hostRunId=slate-001-123 title=RUN 1 durationMs=1000"
        show_slate(adb, 1, 10, "RUN 1", "A | B", 1000)
        self.assertIn("'A | B'", adb.run.call_args.args)
        wait.return_value = wait.return_value.replace("1000", "2500")
        with self.assertRaises(RuntimeError):
            show_slate(adb, 1, 10, "RUN 1", "A | B", 1000)


class CheckerTest(unittest.TestCase):
    def test_perspective_and_order(self):
        corners = [(10, 15), (410, 10), (430, 800), (0, 790)]
        project = projection(corners)
        self.assertEqual(corners, [project(*point) for point in [(0, 0), (1, 0), (1, 1), (0, 1)]])
        with self.assertRaises(ValueError):
            projection(corners[::-1])

    def test_linear_gradient_and_partial_residue(self):
        corners = [(0, 0), (100, 0), (100, 160), (0, 160)]
        self.assertEqual(0, contrast(lambda point: point[0] + point[1] / 2, corners)["maximum"])

        def level(point):
            col, row = point
            return 200 if row // 10 != 3 else 200 - 64 * ((col // 10) % 2)

        result = contrast(level, corners)
        self.assertEqual([0] * 3 + [64] + [0] * 12, result["topToBottom"])
        self.assertEqual(0, result["median"])
        self.assertEqual(64, result["maximum"])


class SnapshotTest(unittest.TestCase):
    def test_allowlist_and_unknown(self):
        result = properties("[ro.product.model]: [Palma]\r\n[ro.serialno]: [private]\n")
        self.assertEqual({"ro.product.model": "Palma"}, result)
        self.assertEqual("unknown", compare(result, {})["ro.product.model"]["status"])
        self.assertEqual("different", compare({"v": "2.73"}, {"v": "1.7"})["v"]["status"])

    def test_kernel_reports_preserve_multiple_values(self):
        lines = ["0 0 W tcon_pmic_setup: vcom[-2730000 uv] from cmdline.",
                 "0 0 W lfe5u_ctrl_set_vcom(): set vcom[273].",
                 "0 0 W lfe5u_ctrl_set_vcom(): set vcom[170].",
                 "9 4 W lfe5u_ctrl_set_vcom(): set vcom[123]."]
        self.assertEqual({"cmdlineVcomMicrovolts": ["-2730000"], "controllerSetVcomRaw": ["170", "273"]},
                         kernel_fields(lines))

    def test_archive_only_imports_known_fields(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "before-services.txt").write_text("private\ndisplay\n", encoding="utf-8")
            (root / "metadata.json").write_text('{"serial":"private","apkSha256":"wrong"}', encoding="utf-8")
            (root / "before-thermal-zones.txt").write_text("type=display-usr\n temp=50400\n", encoding="utf-8")
            self.assertEqual({"listedDisplayServices": ["display"], "display-usrRaw": 50400}, archive_fields(root))

    def test_capture_only_reads(self):
        adb = Mock()
        adb.run.side_effect = lambda *args, **kwargs: "Palma" if args[-1] == "ro.product.model" else ""
        self.assertEqual({"ro.product.model": "Palma"}, capture(adb))
        for call in adb.run.call_args_list:
            self.assertIn(call.args[:2], [("shell", "getprop"), ("shell", "wm"), ("shell", "dumpsys"), ("shell", "pm")])
            self.assertGreaterEqual(len(call.args), 3)

    def test_capture_apk_hash_and_thermal_status(self):
        adb = Mock()
        responses = {"ro.product.model": "Palma", "thermalservice": "HAL Ready: false",
                     "path": "package:/data/app/folder/base.apk", "sha256sum": "a" * 64 + "  base.apk"}
        adb.run.side_effect = lambda *args, **kwargs: responses.get(args[2], responses.get(args[1], ""))
        result = capture(adb)
        self.assertFalse(result["thermalHalReady"])
        self.assertEqual("A" * 64, result["appBaseSha256"])
