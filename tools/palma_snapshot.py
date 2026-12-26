"""Compare allowlisted Palma identifiers and reported configuration, never raw device dumps."""

import argparse
import json
import re
import subprocess
from pathlib import Path

from palma_epd_test import Adb, resolve_adb


PROPERTIES = (
    "ro.product.model", "ro.build.fingerprint", "ro.build.version.release",
    "ro.build.version.security_patch", "ro.build.version.onyxincremental", "ro.sf.lcd_density",
    "vendor.onyx.htcon",
)
SERVICES = {"SurfaceFlinger", "display", "oec_service", "onyx_device_service"}
APP = "dev.palma.screenscrub"
KERNEL = {
    "cmdlineVcomMicrovolts": r"tcon_pmic_setup: vcom\[(-?\d+) uv\] from cmdline",
    "flashVcomRaw": r"lfe5u_flash_read_vcom: read flash \[[\da-fA-F ]+\] vcom\[(\d+)\]",
    "flashFsAgreementRaw": r"lfe5u_flash_vcom_sync\(\): flash vcom and fs vcom is \[(\d+)\]",
    "controllerSetVcomRaw": r"lfe5u_ctrl_set_vcom\(\): set vcom\[(\d+)\]",
    "tconPanel": r"onyx_tcon_init\(\): panel (\d+ x \d+)",
    "tconUserCodeFields": r"lfe5u_probe\(\): read usercode version_id\[(0x\w+)\] product_id\[(0x\w+)\] "
                          r"vendor_id\[(0x\w+)\] reserved\[(0x\w+)\]",
}


def kernel_fields(lines):
    values = {key: set() for key in KERNEL}
    for line in lines:
        if not re.search(r"\b0\s+0\s+[IWE]\s+(?:lfe5u|tcon_pmic|onyx_tcon)", line):
            continue
        for key, pattern in KERNEL.items():
            match = re.search(pattern, line)
            if match:
                values[key].add(" ".join(match.groups()))
    return {key: sorted(entries) for key, entries in values.items() if entries}


def properties(raw):
    return {key: value for key, value in re.findall(r"^\[([^]]+)\]: \[([^\r\n]*)\]\r?$", raw, re.M)
            if key in PROPERTIES and value}


def common_fields(services, package, thermal):
    result = {}
    found = SERVICES.intersection(line.strip() for line in services.splitlines())
    if found:
        result["listedDisplayServices"] = sorted(found)
    version = re.search(r"versionName=([\w.-]+)", package)
    if version:
        result["appVersion"] = version[1]
    ready = re.search(r"HAL Ready: (true|false)", thermal)
    if ready:
        result["thermalHalReady"] = ready[1] == "true"
    return result


def archive_fields(folder):
    def read(name):
        path = folder / name
        return path.read_text(encoding="utf-8", errors="replace") if path.is_file() else ""

    result = properties(read("before-getprop.txt"))
    result.update(common_fields(read("before-services.txt"), read("before-package.txt"),
                                read("before-thermalservice.txt")))
    size = re.search(r'DisplayDeviceInfo\{"Built-in Screen":[^\n]*?, (\d+) x (\d+),', read("before-display.txt"))
    if size:
        result["displaySize"] = "x".join(size.groups())
    for sensor, raw in re.findall(r"type=(display-usr|battery)\s+temp=(-?\d+)", read("before-thermal-zones.txt")):
        result[sensor + "Raw"] = int(raw)
    installed = json.loads(read("metadata.json") or "{}").get("installedApkSha256")
    if installed and re.fullmatch(r"[a-fA-F0-9]{64}", installed):
        result["appBaseSha256"] = installed.upper()
    if (folder / "suite-logcat.txt").is_file():
        with (folder / "suite-logcat.txt").open(encoding="utf-8", errors="replace") as handle:
            result.update(kernel_fields(handle))
    return result


def capture(adb):
    result = {}
    for key in PROPERTIES:
        value = adb.run("shell", "getprop", key).strip()
        if value and "\n" not in value:
            result[key] = value
    if result.get("ro.product.model") != "Palma":
        raise ValueError("expected first-generation Palma")
    result.update(common_fields(adb.run("shell", "dumpsys", "-l", check=False),
                                adb.run("shell", "dumpsys", "package", APP, check=False),
                                adb.run("shell", "dumpsys", "thermalservice", check=False)))
    base = adb.run("shell", "pm", "path", APP, check=False).strip()
    if re.fullmatch(r"package:/[a-zA-Z0-9/_.=+~-]+/base\.apk", base):
        digest = adb.run("shell", "sha256sum", base.removeprefix("package:"), check=False)
        if re.match(r"^[a-fA-F0-9]{64}\s", digest):
            result["appBaseSha256"] = digest[:64].upper()
    for label, args, pattern in (
        ("displaySize", ("wm", "size"), r"Physical size: (\d+x\d+)"),
        ("systemUiVersion", ("dumpsys", "package", "com.android.systemui"), r"versionName=([\w.-]+)"),
        ("onyxVersion", ("dumpsys", "package", "com.onyx"), r"versionName=([^\r\n]+)"),
        ("batteryTemperatureTenthsC", ("dumpsys", "battery"), r"temperature: (-?\d+)"),
    ):
        match = re.search(pattern, adb.run("shell", *args, check=False))
        if match:
            result[label] = match[1].strip()
    return result


def compare(before, after):
    rows = {}
    for key in sorted(before.keys() | after.keys()):
        left, right = before.get(key), after.get(key)
        state = "unknown" if left is None or right is None else "same" if left == right else "different"
        rows[key] = {"before": left, "after": right, "status": state}
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--archive", type=Path, help="saved comprehensive capture: before files, metadata and suite log")
    parser.add_argument("--getprop", type=Path, help="saved getprop text")
    parser.add_argument("--log", type=Path, help="saved threadtime logcat, local only")
    parser.add_argument("--firmware", help="transcribe Version from About Device")
    parser.add_argument("--epd", help="transcribe OnyxEpd")
    parser.add_argument("--vcom", help="displayed VCom in volts; transcription only")
    parser.add_argument("--model", help="transcribe Model")
    parser.add_argument("--android", help="transcribe Android version")
    parser.add_argument("--patch", help="transcribe security patch date")
    parser.add_argument("--serial", help="explicit live ADB read, with owner consent")
    parser.add_argument("--adb")
    parser.add_argument("--compare", nargs=2, type=Path, metavar=("BEFORE", "AFTER"))
    args = parser.parse_args()
    manual = {"firmware": args.firmware, "onyxEpd": args.epd, "displayedVcomVolts": args.vcom,
              "ro.product.model": args.model, "ro.build.version.release": args.android,
              "ro.build.version.security_patch": args.patch}
    if args.archive and (args.getprop or args.log or args.serial or args.compare):
        parser.error("do not mix archive with another input source")
    if (args.serial or args.getprop or args.archive) and (args.model or args.android or args.patch):
        parser.error("do not override properties with transcribed values")
    if args.vcom and not re.fullmatch(r"[+-]?\d+(?:\.\d+)?", args.vcom):
        parser.error("transcribe a numeric reading only")
    if args.output.exists():
        parser.error("use a new output file")
    if args.compare:
        if args.serial or args.getprop or args.log or any(manual.values()):
            parser.error("comparison takes only two snapshots")
        result = compare(*(json.loads(path.read_text(encoding="utf-8")) for path in args.compare))
    else:
        if args.serial and (args.getprop or args.log):
            parser.error("do not mix live and archived evidence")
        result = {key: value for key, value in manual.items() if value}
        if args.archive:
            archived = archive_fields(args.archive)
            if not archived:
                parser.error("no recognized comprehensive capture")
            result.update(archived)
        if args.serial:
            try:
                result.update(capture(Adb(resolve_adb(args.adb), args.serial)))
            except (RuntimeError, OSError, subprocess.SubprocessError):
                parser.error("ADB read failed; check path, authorization and device selection")
        if args.getprop:
            result.update(properties(args.getprop.read_text(encoding="utf-8", errors="replace")))
        if args.log:
            with args.log.open(encoding="utf-8", errors="replace") as handle:
                result.update(kernel_fields(handle))
        if not result:
            parser.error("no recognized observations")
    with args.output.open("x", encoding="utf-8") as handle:
        json.dump(result, handle, indent=2, sort_keys=True)
        handle.write("\n")


if __name__ == "__main__":
    main()
