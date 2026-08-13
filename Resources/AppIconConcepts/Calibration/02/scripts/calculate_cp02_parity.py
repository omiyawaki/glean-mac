#!/usr/bin/env python3
"""Calculate CP02 Blender/Inkscape alpha-mask parity from 4x PNG renders."""

from __future__ import annotations

import argparse
import hashlib
import json
import struct
import zlib
from datetime import datetime, timezone
from pathlib import Path


SUPERSAMPLE_SCALE = 4
ALPHA_THRESHOLD = 128
OUTPUT_SIZE = 1024


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def read_png_alpha(path: Path) -> tuple[int, int, list[int]]:
    data = path.read_bytes()
    if not data.startswith(b"\x89PNG\r\n\x1a\n"):
        raise ValueError(f"not a PNG: {path}")
    offset = 8
    width = height = color_type = bit_depth = None
    idat = bytearray()
    while offset < len(data):
        length = struct.unpack(">I", data[offset : offset + 4])[0]
        chunk_type = data[offset + 4 : offset + 8]
        chunk_data = data[offset + 8 : offset + 8 + length]
        offset += 12 + length
        if chunk_type == b"IHDR":
            width, height, bit_depth, color_type, compression, filter_method, interlace = struct.unpack(">IIBBBBB", chunk_data)
            if bit_depth != 8 or compression != 0 or filter_method != 0 or interlace != 0:
                raise ValueError(f"unsupported PNG IHDR in {path}")
        elif chunk_type == b"IDAT":
            idat.extend(chunk_data)
        elif chunk_type == b"IEND":
            break
    if width is None or height is None or color_type is None:
        raise ValueError(f"missing PNG IHDR: {path}")
    channels_by_type = {0: 1, 2: 3, 4: 2, 6: 4}
    if color_type not in channels_by_type:
        raise ValueError(f"unsupported PNG color type {color_type} in {path}")
    channels = channels_by_type[color_type]
    row_bytes = width * channels
    raw = zlib.decompress(bytes(idat))
    rows: list[bytearray] = []
    pos = 0
    previous = bytearray(row_bytes)
    for _row in range(height):
        filter_type = raw[pos]
        pos += 1
        current = bytearray(raw[pos : pos + row_bytes])
        pos += row_bytes
        for i in range(row_bytes):
            left = current[i - channels] if i >= channels else 0
            up = previous[i]
            upper_left = previous[i - channels] if i >= channels else 0
            if filter_type == 1:
                current[i] = (current[i] + left) & 0xFF
            elif filter_type == 2:
                current[i] = (current[i] + up) & 0xFF
            elif filter_type == 3:
                current[i] = (current[i] + ((left + up) // 2)) & 0xFF
            elif filter_type == 4:
                predictor = paeth(left, up, upper_left)
                current[i] = (current[i] + predictor) & 0xFF
            elif filter_type != 0:
                raise ValueError(f"unsupported PNG row filter {filter_type} in {path}")
        rows.append(current)
        previous = current
    alpha: list[int] = []
    if color_type == 6:
        alpha = [row[i + 3] for row in rows for i in range(0, len(row), 4)]
    elif color_type == 4:
        alpha = [row[i + 1] for row in rows for i in range(0, len(row), 2)]
    else:
        alpha = [255] * (width * height)
    return width, height, alpha


def paeth(a: int, b: int, c: int) -> int:
    p = a + b - c
    pa = abs(p - a)
    pb = abs(p - b)
    pc = abs(p - c)
    if pa <= pb and pa <= pc:
        return a
    if pb <= pc:
        return b
    return c


def downsample_threshold(width: int, height: int, alpha: list[int]) -> list[bool]:
    expected = OUTPUT_SIZE * SUPERSAMPLE_SCALE
    if width != expected or height != expected:
        raise ValueError(f"expected {expected}x{expected} supersampled mask, observed {width}x{height}")
    out: list[bool] = []
    block_area = SUPERSAMPLE_SCALE * SUPERSAMPLE_SCALE
    for y in range(OUTPUT_SIZE):
        for x in range(OUTPUT_SIZE):
            total = 0
            for yy in range(SUPERSAMPLE_SCALE):
                row = (y * SUPERSAMPLE_SCALE + yy) * width
                for xx in range(SUPERSAMPLE_SCALE):
                    total += alpha[row + x * SUPERSAMPLE_SCALE + xx]
            out.append((total / block_area) >= ALPHA_THRESHOLD)
    return out


def boundary(mask: list[bool], size: int = OUTPUT_SIZE) -> set[int]:
    out: set[int] = set()
    for y in range(size):
        for x in range(size):
            idx = y * size + x
            value = mask[idx]
            for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
                if nx < 0 or ny < 0 or nx >= size or ny >= size:
                    out.add(idx)
                    break
                if mask[ny * size + nx] != value:
                    out.add(idx)
                    break
    return out


def chessboard_distance_to_sources(sources: set[int], size: int = OUTPUT_SIZE) -> list[int]:
    inf = size * 4
    distance = [inf] * (size * size)
    queue: list[int] = []
    for idx in sources:
        distance[idx] = 0
        queue.append(idx)
    head = 0
    while head < len(queue):
        idx = queue[head]
        head += 1
        x = idx % size
        y = idx // size
        next_distance = distance[idx] + 1
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                if dx == 0 and dy == 0:
                    continue
                nx = x + dx
                ny = y + dy
                if nx < 0 or ny < 0 or nx >= size or ny >= size:
                    continue
                nidx = ny * size + nx
                if next_distance < distance[nidx]:
                    distance[nidx] = next_distance
                    queue.append(nidx)
    return distance


def bidirectional_boundary_distance(left_boundary: set[int], right_boundary: set[int], size: int = OUTPUT_SIZE) -> int:
    if not left_boundary and not right_boundary:
        return 0
    if not left_boundary or not right_boundary:
        return size
    right_distance = chessboard_distance_to_sources(right_boundary, size)
    left_distance = chessboard_distance_to_sources(left_boundary, size)
    left_to_right = max(right_distance[idx] for idx in left_boundary)
    right_to_left = max(left_distance[idx] for idx in right_boundary)
    return max(left_to_right, right_to_left)


def calculate_mask_metrics(blender: list[bool], inkscape: list[bool], size: int = OUTPUT_SIZE) -> dict:
    intersection = sum(1 for left, right in zip(blender, inkscape) if left and right)
    union = sum(1 for left, right in zip(blender, inkscape) if left or right)
    iou = 1.0 if union == 0 else intersection / union
    blender_boundary = boundary(blender, size)
    inkscape_boundary = boundary(inkscape, size)
    discrepancy = len(blender_boundary.symmetric_difference(inkscape_boundary))
    boundary_distance = bidirectional_boundary_distance(blender_boundary, inkscape_boundary, size)
    return {
        "intersection_pixels": intersection,
        "union_pixels": union,
        "iou": iou,
        "boundary_symmetric_difference_pixels": discrepancy,
        "output_pixel_boundary_discrepancy": boundary_distance,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--blender-mask", required=True, type=Path)
    parser.add_argument("--inkscape-mask", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    bw, bh, ba = read_png_alpha(args.blender_mask)
    iw, ih, ia = read_png_alpha(args.inkscape_mask)
    blender = downsample_threshold(bw, bh, ba)
    inkscape = downsample_threshold(iw, ih, ia)
    metrics = calculate_mask_metrics(blender, inkscape)
    report = {
        "schema_version": 1,
        "generated_at": utc_now(),
        "method": "4x supersampled alpha, 1024px thresholded block-average downsample",
        "supersample_scale": SUPERSAMPLE_SCALE,
        "alpha_threshold": ALPHA_THRESHOLD,
        "blender_mask": str(args.blender_mask),
        "blender_mask_sha256": sha256(args.blender_mask),
        "inkscape_mask": str(args.inkscape_mask),
        "inkscape_mask_sha256": sha256(args.inkscape_mask),
        "output_size": OUTPUT_SIZE,
        "intersection_pixels": metrics["intersection_pixels"],
        "union_pixels": metrics["union_pixels"],
        "iou": metrics["iou"],
        "required_iou": 0.999,
        "boundary_metric": "bidirectional chessboard distance between thresholded output-pixel boundaries",
        "boundary_symmetric_difference_pixels": metrics["boundary_symmetric_difference_pixels"],
        "output_pixel_boundary_discrepancy": metrics["output_pixel_boundary_discrepancy"],
        "required_output_pixel_boundary_discrepancy_max": 1,
        "status": "passed" if metrics["iou"] >= 0.999 and metrics["output_pixel_boundary_discrepancy"] <= 1 else "failed",
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(args.output)
    return 0 if report["status"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
