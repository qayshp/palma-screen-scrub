"""Exploratory texture check on a photographed ten-column checker, not an efficacy score."""

import argparse
import json
import statistics
from pathlib import Path


def projection(corners):
    top_left, top_right, bottom_right, bottom_left = corners
    for index, point in enumerate(corners):
        following = corners[(index + 1) % 4]
        previous = corners[index - 1]
        if ((following[0] - point[0]) * (previous[1] - point[1]) <=
                (following[1] - point[1]) * (previous[0] - point[0])):
            raise ValueError("use four convex corners clockwise from top left")
    right = [top_right[axis] - bottom_right[axis] for axis in (0, 1)]
    bottom = [bottom_left[axis] - bottom_right[axis] for axis in (0, 1)]
    offset = [top_left[axis] - top_right[axis] + bottom_right[axis] - bottom_left[axis] for axis in (0, 1)]
    determinant = right[0] * bottom[1] - bottom[0] * right[1]
    tilt_x = (offset[0] * bottom[1] - bottom[0] * offset[1]) / determinant
    tilt_y = (right[0] * offset[1] - offset[0] * right[1]) / determinant

    def project(horizontal, vertical):
        weight = 1 + tilt_x * horizontal + tilt_y * vertical
        return tuple(round((top_left[axis] * (1 - horizontal - vertical) +
                            top_right[axis] * horizontal * (1 + tilt_x) +
                            bottom_left[axis] * vertical * (1 + tilt_y)) / weight) for axis in (0, 1))

    return project


def contrast(sample, corners):
    project = projection(corners)
    strips = []
    for strip in range(16):
        readings = []
        for fraction in (0.2, 0.5, 0.8):
            levels = []
            for column in range(1, 9):
                levels.append(statistics.median(
                    sample(project((column + phase) / 10, (strip + fraction) / 16))
                    for phase in (0.35, 0.5, 0.65)
                ))
            readings.append(abs(sum((left - 2 * center + right) * (-1) ** index
                                    for index, (left, center, right) in enumerate(
                                        zip(levels, levels[1:], levels[2:]))) / 12))
        strips.append(round(statistics.median(readings), 2))
    return {"units": "8-bit green code differences, not calibrated luminance",
            "topToBottom": strips, "median": round(statistics.median(strips), 3), "maximum": max(strips)}


def frame_texture(sample):
    rows = [[sample((116 + 5 * column, 160 + 4 * row)) for column in range(56)]
            for row in range(144)]
    brightness = sum(sum(row) for row in rows)
    edges = sum(abs(left - right) for row in rows for left, right in zip(row, row[1:]))
    return {"meanGreen": round(brightness / (144 * 56), 2),
            "meanAbsDeltaX5": round(edges / (144 * 55), 3)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", type=Path, help="decoded orientation, uncropped, requires Pillow")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--corners", type=int, nargs=8, metavar="PX",
                      help="x y pairs bounding content clockwise from top left, excluding system bars")
    mode.add_argument("--frame-texture", action="store_true",
                      help="replay the historical fixed grid on a 512 x 910 corrective video frame")
    args = parser.parse_args()
    from PIL import Image

    with Image.open(args.image) as photo:
        if args.frame_texture:
            if photo.size != (512, 910):
                parser.error("frame texture requires an original 512 x 910 frame")
            result = frame_texture(photo.convert("RGB").getchannel("G").getpixel)
        else:
            points = list(zip(args.corners[::2], args.corners[1::2]))
            if any(not (0 <= col < photo.width and 0 <= row < photo.height) for col, row in points):
                parser.error("corner outside image")
            plane = photo.convert("RGB").getchannel("G")
            result = {"corners": points, **contrast(plane.getpixel, points)}
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
