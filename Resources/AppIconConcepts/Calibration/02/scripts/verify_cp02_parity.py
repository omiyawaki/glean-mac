#!/usr/bin/env python3
"""Independent, target-free verifier for CP02 alpha-mask parity reports.

This module intentionally shares no PNG parser, thresholding implementation,
boundary extractor, or distance-transform code with the parity producer.
"""

from __future__ import annotations

import struct
import zlib
from pathlib import Path

from cp02_geometry import (
    EXPECTED_FOREGROUND_BBOX,
    EXPECTED_FOREGROUND_COMPONENT_COUNT,
    EXPECTED_FOREGROUND_PIXEL_COUNT_RANGE,
    FOREGROUND_BBOX_TOLERANCE,
)


SUPERSAMPLE_SCALE = 4
ALPHA_THRESHOLD = 128
OUTPUT_SIZE = 1024
REQUIRED_IOU = 0.999
REQUIRED_OUTPUT_PIXEL_BOUNDARY_DISCREPANCY_MAX = 1


def _paeth(left: int, up: int, upper_left: int) -> int:
    estimate = left + up - upper_left
    distances = (abs(estimate - left), abs(estimate - up), abs(estimate - upper_left))
    return (left, up, upper_left)[distances.index(min(distances))]


def read_png_alpha_independent(path: Path) -> tuple[int, int, list[int]]:
    data = path.read_bytes()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError(f"not a PNG: {path}")
    cursor = 8
    width = height = bit_depth = color_type = None
    compressed = bytearray()
    saw_iend = False
    while cursor < len(data):
        if cursor + 12 > len(data):
            raise ValueError(f"truncated PNG chunk header: {path}")
        length = struct.unpack(">I", data[cursor : cursor + 4])[0]
        end = cursor + 12 + length
        if end > len(data):
            raise ValueError(f"truncated PNG chunk payload: {path}")
        kind = data[cursor + 4 : cursor + 8]
        payload = data[cursor + 8 : cursor + 8 + length]
        expected_crc = struct.unpack(">I", data[cursor + 8 + length : end])[0]
        if zlib.crc32(kind + payload) & 0xFFFFFFFF != expected_crc:
            raise ValueError(f"PNG chunk CRC mismatch for {kind!r}: {path}")
        cursor = end
        if kind == b"IHDR":
            if width is not None or length != 13:
                raise ValueError(f"duplicate or malformed PNG IHDR: {path}")
            width, height, bit_depth, color_type, compression, filter_method, interlace = struct.unpack(
                ">IIBBBBB", payload
            )
            if width <= 0 or height <= 0:
                raise ValueError(f"invalid PNG dimensions: {path}")
            if bit_depth != 8 or compression != 0 or filter_method != 0 or interlace != 0:
                raise ValueError(f"unsupported PNG IHDR: {path}")
        elif kind == b"IDAT":
            compressed.extend(payload)
        elif kind == b"IEND":
            if length != 0:
                raise ValueError(f"malformed PNG IEND: {path}")
            saw_iend = True
            break
    if width is None or height is None or color_type is None or not saw_iend:
        raise ValueError(f"incomplete PNG structure: {path}")
    channels = {4: 2, 6: 4}.get(color_type)
    if channels is None:
        raise ValueError(f"alpha-bearing grayscale+alpha or RGBA PNG required; observed color type {color_type}: {path}")
    row_bytes = width * channels
    raw = zlib.decompress(bytes(compressed))
    if len(raw) != height * (row_bytes + 1):
        raise ValueError(f"unexpected decompressed PNG byte count: {path}")
    rows: list[bytearray] = []
    previous = bytearray(row_bytes)
    cursor = 0
    for _ in range(height):
        filter_type = raw[cursor]
        cursor += 1
        row = bytearray(raw[cursor : cursor + row_bytes])
        cursor += row_bytes
        for index in range(row_bytes):
            left = row[index - channels] if index >= channels else 0
            up = previous[index]
            upper_left = previous[index - channels] if index >= channels else 0
            if filter_type == 1:
                predictor = left
            elif filter_type == 2:
                predictor = up
            elif filter_type == 3:
                predictor = (left + up) // 2
            elif filter_type == 4:
                predictor = _paeth(left, up, upper_left)
            elif filter_type == 0:
                predictor = 0
            else:
                raise ValueError(f"unsupported PNG row filter {filter_type}: {path}")
            row[index] = (row[index] + predictor) & 0xFF
        rows.append(row)
        previous = row
    alpha_offset = 1 if color_type == 4 else 3
    return width, height, [row[index + alpha_offset] for row in rows for index in range(0, row_bytes, channels)]


def downsample_threshold_independent(width: int, height: int, alpha: list[int]) -> list[bool]:
    expected = OUTPUT_SIZE * SUPERSAMPLE_SCALE
    if (width, height) != (expected, expected):
        raise ValueError(f"expected {expected}x{expected} supersampled mask, observed {width}x{height}")
    if len(alpha) != width * height:
        raise ValueError(f"alpha sample count mismatch: {len(alpha)} != {width * height}")
    threshold_total = ALPHA_THRESHOLD * SUPERSAMPLE_SCALE * SUPERSAMPLE_SCALE
    result = [False] * (OUTPUT_SIZE * OUTPUT_SIZE)
    for out_y in range(OUTPUT_SIZE):
        source_y = out_y * SUPERSAMPLE_SCALE
        for out_x in range(OUTPUT_SIZE):
            source_x = out_x * SUPERSAMPLE_SCALE
            total = sum(
                alpha[(source_y + dy) * width + source_x + dx]
                for dy in range(SUPERSAMPLE_SCALE)
                for dx in range(SUPERSAMPLE_SCALE)
            )
            result[out_y * OUTPUT_SIZE + out_x] = total >= threshold_total
    return result


def _boundary(mask: list[bool], size: int) -> set[int]:
    if len(mask) != size * size:
        raise ValueError(f"mask sample count mismatch: {len(mask)} != {size * size}")
    result: set[int] = set()
    for index, value in enumerate(mask):
        if not value:
            continue
        x, y = index % size, index // size
        if x == 0 or y == 0 or x == size - 1 or y == size - 1:
            result.add(index)
            continue
        if any(not mask[neighbor] for neighbor in (index - 1, index + 1, index - size, index + size)):
            result.add(index)
    return result


def foreground_bbox_independent(mask: list[bool], size: int = OUTPUT_SIZE) -> list[int]:
    left = size
    top = size
    right = -1
    bottom = -1
    for index, value in enumerate(mask):
        if not value:
            continue
        x, y = index % size, index // size
        left = min(left, x)
        top = min(top, y)
        right = max(right, x)
        bottom = max(bottom, y)
    if right < left or bottom < top:
        raise ValueError("foreground bounding box is undefined for an empty mask")
    return [left, top, right + 1, bottom + 1]


def bbox_matches_contract_independent(bbox: list[int]) -> bool:
    return len(bbox) == 4 and all(
        abs(float(observed) - expected) <= FOREGROUND_BBOX_TOLERANCE
        for observed, expected in zip(bbox, EXPECTED_FOREGROUND_BBOX)
    )


def foreground_component_count_independent(mask: list[bool], size: int = OUTPUT_SIZE) -> int:
    """Count 4-connected foreground components with a scanline union-find."""

    if len(mask) != size * size:
        raise ValueError(f"mask sample count mismatch: {len(mask)} != {size * size}")
    parents = [0]

    def make_label() -> int:
        parents.append(len(parents))
        return len(parents) - 1

    def find(label: int) -> int:
        root = label
        while parents[root] != root:
            root = parents[root]
        while parents[label] != label:
            parent = parents[label]
            parents[label] = root
            label = parent
        return root

    def union(first: int, second: int) -> int:
        first_root = find(first)
        second_root = find(second)
        if first_root == second_root:
            return first_root
        keep, merge = sorted((first_root, second_root))
        parents[merge] = keep
        return keep

    previous = [0] * size
    observed_labels: set[int] = set()
    for y in range(size):
        current = [0] * size
        row = y * size
        for x in range(size):
            if not mask[row + x]:
                continue
            left = current[x - 1] if x > 0 else 0
            above = previous[x]
            if left and above:
                label = union(left, above)
            elif left or above:
                label = find(left or above)
            else:
                label = make_label()
            current[x] = label
            observed_labels.add(label)
        previous = current
    return len({find(label) for label in observed_labels})


def foreground_pixel_count_matches_contract_independent(count: int) -> bool:
    lower, upper = EXPECTED_FOREGROUND_PIXEL_COUNT_RANGE
    return not isinstance(count, bool) and isinstance(count, int) and lower <= count <= upper


def parity_acceptance_passes_independent(metrics: dict, size: int = OUTPUT_SIZE) -> bool:
    """Independently apply every production parity and silhouette gate."""

    return (
        size == OUTPUT_SIZE
        and metrics.get("iou", -1.0) >= REQUIRED_IOU
        and metrics.get("output_pixel_boundary_discrepancy", size + 1)
        <= REQUIRED_OUTPUT_PIXEL_BOUNDARY_DISCREPANCY_MAX
        and bbox_matches_contract_independent(metrics.get("blender_foreground_bbox", []))
        and bbox_matches_contract_independent(metrics.get("inkscape_foreground_bbox", []))
        and foreground_pixel_count_matches_contract_independent(metrics.get("blender_foreground_pixels"))
        and foreground_pixel_count_matches_contract_independent(metrics.get("inkscape_foreground_pixels"))
        and metrics.get("blender_foreground_component_count") == EXPECTED_FOREGROUND_COMPONENT_COUNT
        and metrics.get("inkscape_foreground_component_count") == EXPECTED_FOREGROUND_COMPONENT_COUNT
    )


def expected_parity_status_independent(metrics: dict, size: int = OUTPUT_SIZE) -> str:
    return "passed" if parity_acceptance_passes_independent(metrics, size) else "failed"


def parity_report_failures_independent(report: dict, metrics: dict, size: int = OUTPUT_SIZE) -> list[str]:
    """Compare a producer report with independently recomputed mask metrics."""

    failures: list[str] = []
    for key in (
        "intersection_pixels",
        "union_pixels",
        "blender_foreground_pixels",
        "inkscape_foreground_pixels",
        "blender_foreground_bbox",
        "inkscape_foreground_bbox",
        "blender_foreground_component_count",
        "inkscape_foreground_component_count",
        "boundary_symmetric_difference_pixels",
        "output_pixel_boundary_discrepancy",
    ):
        if report.get(key) != metrics.get(key):
            failures.append(f"parity report {key} disagrees with independent recomputation")
    try:
        iou_matches = abs(float(report.get("iou")) - float(metrics.get("iou"))) <= 1e-12
    except (TypeError, ValueError):
        iou_matches = False
    if not iou_matches:
        failures.append("parity report iou disagrees with independent recomputation")
    expected_metadata = {
        "required_iou": REQUIRED_IOU,
        "required_output_pixel_boundary_discrepancy_max": REQUIRED_OUTPUT_PIXEL_BOUNDARY_DISCREPANCY_MAX,
        "expected_foreground_bbox": list(EXPECTED_FOREGROUND_BBOX),
        "foreground_bbox_tolerance": FOREGROUND_BBOX_TOLERANCE,
        "expected_foreground_pixel_count_range": list(EXPECTED_FOREGROUND_PIXEL_COUNT_RANGE),
        "expected_foreground_component_count": EXPECTED_FOREGROUND_COMPONENT_COUNT,
        "foreground_component_connectivity": 4,
    }
    for key, expected in expected_metadata.items():
        if report.get(key) != expected:
            failures.append(f"parity report {key} contract metadata mismatch")
    expected_status = expected_parity_status_independent(metrics, size)
    if report.get("status") != expected_status:
        failures.append(
            f"parity report status disagrees with independent acceptance: "
            f"{report.get('status')!r} != {expected_status!r}"
        )
    return failures


def _chessboard_distance_transform(sources: set[int], size: int) -> list[int]:
    infinity = size * 4
    distance = [infinity] * (size * size)
    for index in sources:
        distance[index] = 0
    for y in range(size):
        for x in range(size):
            index = y * size + x
            neighbors = []
            if x > 0:
                neighbors.append(distance[index - 1])
            if y > 0:
                neighbors.append(distance[index - size])
                if x > 0:
                    neighbors.append(distance[index - size - 1])
                if x + 1 < size:
                    neighbors.append(distance[index - size + 1])
            if neighbors:
                distance[index] = min(distance[index], min(neighbors) + 1)
    for y in range(size - 1, -1, -1):
        for x in range(size - 1, -1, -1):
            index = y * size + x
            neighbors = []
            if x + 1 < size:
                neighbors.append(distance[index + 1])
            if y + 1 < size:
                neighbors.append(distance[index + size])
                if x > 0:
                    neighbors.append(distance[index + size - 1])
                if x + 1 < size:
                    neighbors.append(distance[index + size + 1])
            if neighbors:
                distance[index] = min(distance[index], min(neighbors) + 1)
    return distance


def calculate_mask_metrics_independent(left: list[bool], right: list[bool], size: int = OUTPUT_SIZE) -> dict:
    if len(left) != size * size or len(right) != size * size:
        raise ValueError("mask dimensions do not match declared output size")
    left_foreground = sum(left)
    right_foreground = sum(right)
    canvas_pixels = size * size
    if left_foreground in (0, canvas_pixels) or right_foreground in (0, canvas_pixels):
        raise ValueError("each parity mask must contain both foreground and transparent background pixels")
    intersection = sum(a and b for a, b in zip(left, right))
    union = sum(a or b for a, b in zip(left, right))
    left_boundary = _boundary(left, size)
    right_boundary = _boundary(right, size)
    left_bbox = foreground_bbox_independent(left, size)
    right_bbox = foreground_bbox_independent(right, size)
    left_components = foreground_component_count_independent(left, size)
    right_components = foreground_component_count_independent(right, size)
    if not left_boundary and not right_boundary:
        maximum_distance = 0
    elif not left_boundary or not right_boundary:
        maximum_distance = size
    else:
        to_right = _chessboard_distance_transform(right_boundary, size)
        to_left = _chessboard_distance_transform(left_boundary, size)
        maximum_distance = max(
            max(to_right[index] for index in left_boundary),
            max(to_left[index] for index in right_boundary),
        )
    if union == 0:
        raise ValueError("parity mask union is empty")
    return {
        "intersection_pixels": intersection,
        "union_pixels": union,
        "blender_foreground_pixels": left_foreground,
        "inkscape_foreground_pixels": right_foreground,
        "blender_foreground_bbox": left_bbox,
        "inkscape_foreground_bbox": right_bbox,
        "blender_foreground_component_count": left_components,
        "inkscape_foreground_component_count": right_components,
        "iou": intersection / union,
        "boundary_symmetric_difference_pixels": len(left_boundary ^ right_boundary),
        "output_pixel_boundary_discrepancy": maximum_distance,
    }
