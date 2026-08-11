#!/usr/bin/env python3
"""Build and review the complete Round 1 achromatic app-icon study set.

The geometry below is deliberately authored as broad editable vector masses.
It is not an image-generation or tracing pipeline. The renderer exists to keep
the controlled 5 x 6 matrix, source SVGs, actual-size previews, and integrity
report reproducible.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import xml.etree.ElementTree as ET
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError as exc:  # pragma: no cover - environment guidance
    raise SystemExit("Pillow is required; use the workspace Python documented in README.md") from exc


SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parents[4]
STUDIES_DIR = SCRIPT_DIR / "studies"
REGISTER_PATH = SCRIPT_DIR / "study-register.json"
PROMOTED_REVIEW_DIR = SCRIPT_DIR / "review"
DEFAULT_OUTPUT = REPO_ROOT / ".build/icon-design/round-01/achromatic-divergence"
FONT_PATH = Path("/System/Library/Fonts/SFNS.ttf")

PAPER = "#D8D8D8"
PAGE_EDGE = "#AAAAAA"
CONTAINER = "#787878"
BINDING = "#4A4A4A"
ALLOWED_COLORS = {PAPER, PAGE_EDGE, CONTAINER, BINDING}
LIGHT_FIELD = "#FFFFFF"
DARK_FIELD = "#121212"
BOARD_BG = "#E9E8E4"
CARD_BG = "#FAFAF8"
INK = "#1A1B1E"
SECONDARY = "#6D7075"
HAIRLINE = "#D0CEC8"
MIN_SAFE_MARGIN = 80


@dataclass(frozen=True)
class Study:
    id: str
    family: str
    pose: str
    behavior: str
    intended_reading: str
    principal_risk: str
    value_masses: int


FAMILIES = [
    (
        "treasury_tag_dossier",
        "An actively handled scholarly case file with a dominant irregular sheet block",
        "clipboard_or_binder",
    ),
    (
        "accordion_expansion_folder",
        "Accumulated papers visibly swelling a quiet gusseted enclosure",
        "generic_office_folder_or_briefcase",
    ),
    (
        "four_flap_archival_chemise",
        "A deliberately gathered paper block held by asymmetric protective planes",
        "parcel_wallet_or_origami",
    ),
    (
        "sewn_offprint_fascicle",
        "Several irregular scholarly offprints gathered as one handled packet",
        "book_or_notebook",
    ),
    (
        "pressboard_compressor_file",
        "A dense working dossier visibly compressed between rigid cover planes",
        "office_binder_or_clipboard",
    ),
]

VARIANTS = [
    ("frontal", "compressed"),
    ("frontal", "overfilled"),
    ("frontal", "partially_revealed"),
    ("shallow_three_quarter", "compressed"),
    ("shallow_three_quarter", "overfilled"),
    ("shallow_three_quarter", "partially_revealed"),
]

BLIND_ORDER = [
    "F14", "F03", "F26", "F09", "F20",
    "F01", "F18", "F29", "F11", "F23",
    "F07", "F16", "F30", "F04", "F21",
    "F12", "F25", "F06", "F19", "F15",
    "F28", "F10", "F02", "F24", "F17",
    "F05", "F22", "F08", "F27", "F13",
]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write-sources", action="store_true")
    parser.add_argument(
        "--promote-review",
        action="store_true",
        help="Replace the tracked gate boards and deterministic review manifest.",
    )
    parser.add_argument("--verify-only", action="store_true")
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    return parser.parse_args()


def font(size: int, weight: str = "Regular") -> ImageFont.FreeTypeFont:
    result = ImageFont.truetype(str(FONT_PATH), size=size)
    try:
        result.set_variation_by_name(weight)
    except (AttributeError, OSError):
        pass
    return result


def sha256_path(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def report_path(path: Path) -> str:
    try:
        return str(path.relative_to(REPO_ROOT))
    except ValueError:
        return str(path)


def fmt(value: float) -> str:
    return f"{value:.1f}".rstrip("0").rstrip(".")


def path(d: str, fill: str, *, stroke: str | None = None, width: int = 0) -> str:
    attrs = [f'd="{d}"', f'fill="{fill}"']
    if stroke:
        attrs.extend(
            [
                f'stroke="{stroke}"',
                f'stroke-width="{width}"',
                'stroke-linejoin="round"',
                'stroke-linecap="round"',
            ]
        )
    return f"<path {' '.join(attrs)}/>"


def polygon(points: list[tuple[float, float]], fill: str, *, stroke: str | None = None, width: int = 0) -> str:
    point_text = " ".join(f"{fmt(x)},{fmt(y)}" for x, y in points)
    attrs = [f'points="{point_text}"', f'fill="{fill}"']
    if stroke:
        attrs.extend(
            [
                f'stroke="{stroke}"',
                f'stroke-width="{width}"',
                'stroke-linejoin="round"',
            ]
        )
    return f"<polygon {' '.join(attrs)}/>"


def group(elements: list[str], transform: str | None = None) -> str:
    attr = f' transform="{transform}"' if transform else ""
    return f"<g{attr}>\n" + "\n".join(elements) + "\n</g>"


def svg_document(study_id: str, elements: list[str]) -> str:
    return "\n".join(
        [
            '<?xml version="1.0" encoding="UTF-8"?>',
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1024 1024" width="1024" height="1024">',
            f"  <title>{study_id}</title>",
            "  <metadata>Round 1 achromatic study; flat editable vector geometry.</metadata>",
            '  <g shape-rendering="geometricPrecision" transform="matrix(0.86 0 0 0.86 71.68 71.68)">',
            *[f"    {line}" for element in elements for line in element.splitlines()],
            "  </g>",
            "</svg>",
            "",
        ]
    )


def front_packet(
    *,
    left: int,
    top: int,
    right: int,
    bottom: int,
    thickness: int,
    swell: int = 0,
    lean: int = 0,
) -> list[str]:
    """A frontal packet whose layered fore-edge remains structural at 32 px."""
    edge_top = bottom - thickness
    crown = max(34, min(68, 32 + swell))
    crown_page = (
        f"M {left + 30} {top - crown} C {left + 150} {top - crown - 14}, "
        f"{right - 92} {top - crown + 12}, {right + 28 + swell} {top - crown - 8} "
        f"L {right + 30 + swell} {edge_top - 28} C {right - 102} {edge_top - 10}, "
        f"{left + 148} {edge_top - 25}, {left + 28} {edge_top - 12} Z"
    )
    edge = (
        f"M {left + 6} {top + 22} C {left + 130} {top + 2}, {right - 116} {top + 24}, {right - 8} {top + 6} "
        f"L {right + 20 + swell} {bottom - 44} L {right + 4 + swell} {bottom - 18} "
        f"C {right - 82} {bottom + 8}, {right - 190} {bottom - 4}, {right - 264} {bottom + 12} "
        f"C {left + 168} {bottom - 2}, {left + 70} {bottom + 11}, {left - 16 - swell} {bottom - 18} "
        f"L {left - 8 - swell} {top + 48} Z"
    )
    paper = (
        f"M {left + 10 + lean} {top} C {left + 132} {top - 20}, {right - 112} {top + 12}, {right - 12} {top - 8} "
        f"C {right + 3 + swell} {top + 120}, {right + 8 + swell} {edge_top - 104}, {right - 2} {edge_top - 9} "
        f"C {right - 130} {edge_top + 8}, {left + 118} {edge_top - 10}, {left + lean} {edge_top + 1} "
        f"C {left - 16 - swell} {edge_top - 108}, {left - 5} {top + 114}, {left + 10 + lean} {top} Z"
    )
    first_page_lip = (
        f"M {left + 4} {edge_top + thickness * 0.25} C {left + 138} {edge_top + thickness * 0.15}, "
        f"{right - 118} {edge_top + thickness * 0.29}, {right + 8 + swell} {edge_top + thickness * 0.18} "
        f"L {right + 7 + swell} {edge_top + thickness * 0.35} C {right - 125} {edge_top + thickness * 0.45}, "
        f"{left + 132} {edge_top + thickness * 0.34}, {left + 2} {edge_top + thickness * 0.44} Z"
    )
    second_page_lip = (
        f"M {left + 22} {edge_top + thickness * 0.61} C {left + 152} {edge_top + thickness * 0.52}, "
        f"{right - 132} {edge_top + thickness * 0.66}, {right - 10 + swell} {edge_top + thickness * 0.55} "
        f"L {right - 8 + swell} {edge_top + thickness * 0.72} C {right - 146} {edge_top + thickness * 0.83}, "
        f"{left + 142} {edge_top + thickness * 0.73}, {left + 20} {edge_top + thickness * 0.82} Z"
    )
    return [
        path(crown_page, PAGE_EDGE),
        path(edge, PAGE_EDGE),
        path(first_page_lip, PAPER),
        path(second_page_lip, PAPER),
        path(paper, PAPER),
    ]


def perspective_packet(
    *,
    top_left: tuple[int, int],
    top_right: tuple[int, int],
    bottom_right: tuple[int, int],
    bottom_left: tuple[int, int],
    depth: int,
    swell: int = 0,
) -> list[str]:
    tlx, tly = top_left
    trx, try_ = top_right
    brx, bry = bottom_right
    blx, bly = bottom_left
    front_face = [
        (blx, bly),
        (brx, bry),
        (brx - 6 + swell, bry + depth),
        (blx + 16, bly + depth + 14),
    ]
    right_face = [
        (trx, try_),
        (brx, bry),
        (brx - 6 + swell, bry + depth),
        (trx + 12 + swell, try_ + depth - 2),
    ]
    page_lip_one = [
        (blx + 8, bly + depth * 0.24),
        (brx - 3, bry + depth * 0.24),
        (brx - 4, bry + depth * 0.42),
        (blx + 11, bly + depth * 0.42 + 4),
    ]
    page_lip_two = [
        (blx + 14, bly + depth * 0.62),
        (brx - 8, bry + depth * 0.62),
        (brx - 10, bry + depth * 0.79),
        (blx + 17, bly + depth * 0.79 + 3),
    ]
    top_face = (
        f"M {tlx} {tly} C {tlx + 120} {tly - 18}, {trx - 100} {try_ + 6}, {trx} {try_} "
        f"L {brx} {bry} C {brx - 130} {bry + 4}, {blx + 115} {bly - 12}, {blx} {bly} Z"
    )
    crown_plane = [
        (tlx + 22, tly - 40),
        (trx + 30, try_ - 34),
        (brx + 34, bry - 21),
        (blx + 24, bly - 18),
    ]
    return [
        polygon(crown_plane, PAGE_EDGE),
        polygon(front_face, PAGE_EDGE),
        polygon(right_face, PAGE_EDGE),
        polygon(page_lip_one, PAPER),
        polygon(page_lip_two, PAPER),
        path(top_face, PAPER),
    ]


def projected_lower_plane(
    *,
    top_left: tuple[int, int],
    top_right: tuple[int, int],
    bottom_right: tuple[int, int],
    bottom_left: tuple[int, int],
    start: float,
    fill: str,
    extension: int = 0,
) -> str:
    """A cover or flap hinged to, and overlapping, one projected packet plane."""
    left_x = top_left[0] + (bottom_left[0] - top_left[0]) * start
    left_y = top_left[1] + (bottom_left[1] - top_left[1]) * start
    right_x = top_right[0] + (bottom_right[0] - top_right[0]) * start
    right_y = top_right[1] + (bottom_right[1] - top_right[1]) * start
    return polygon(
        [
            (left_x, left_y),
            (right_x, right_y),
            (bottom_right[0] + extension, bottom_right[1] + extension),
            (bottom_left[0] - extension // 2, bottom_left[1] + extension),
        ],
        fill,
    )


def treasury_dossier(pose: str, behavior: str) -> list[str]:
    if pose == "frontal":
        dimensions = {
            "compressed": (248, 170, 788, 826, 150, 0),
            "overfilled": (220, 132, 812, 842, 224, 26),
            "partially_revealed": (258, 244, 800, 838, 176, 8),
        }
        left, top, right, bottom, thickness, swell = dimensions[behavior]
        elements = [
            path("M 205 204 Q 240 171 298 187 L 814 207 L 793 856 L 198 821 Z", CONTAINER),
        ]
        if behavior == "partially_revealed":
            elements.append(path("M 335 112 C 460 79 689 111 795 84 L 813 536 C 694 563 458 537 348 565 Z", PAPER))
        elements.extend(front_packet(left=left, top=top, right=right, bottom=bottom, thickness=thickness, swell=swell, lean=6))
        elements.append(path(f"M {left - 26} {top + 62} Q {left + 18} {top + 27} {left + 82} {top + 54} L {left + 78} {top + 142} Q {left + 17} {top + 166} {left - 28} {top + 132} Z", BINDING))
        elements.append(path(f"M {left - 29} {top + 202} Q {left + 15} {top + 174} {left + 76} {top + 198} L {left + 72} {top + 286} Q {left + 11} {top + 311} {left - 32} {top + 273} Z", BINDING))
        return [group(elements, "rotate(-1.2 512 512)")]
    else:
        depth = {"compressed": 132, "overfilled": 194, "partially_revealed": 154}[behavior]
        coords = {
            "compressed": ((268, 228), (735, 148), (827, 630), (326, 744)),
            "overfilled": ((232, 178), (760, 92), (864, 640), (294, 775)),
            "partially_revealed": ((276, 286), (746, 201), (838, 651), (334, 770)),
        }[behavior]
        elements = [polygon([(190, 286), (718, 177), (867, 684), (300, 874)], CONTAINER)]
        if behavior == "partially_revealed":
            elements.append(path("M 326 126 C 453 84 666 101 770 65 L 846 486 C 730 523 500 513 384 548 Z", PAPER))
        elements.extend(perspective_packet(top_left=coords[0], top_right=coords[1], bottom_right=coords[2], bottom_left=coords[3], depth=depth, swell=18 if behavior == "overfilled" else 0))
        elements.append(polygon([(209, 315), (301, 273), (318, 361), (226, 406)], BINDING))
        elements.append(polygon([(235, 449), (329, 405), (347, 495), (252, 544)], BINDING))
        return elements


def accordion_folder(pose: str, behavior: str) -> list[str]:
    if pose == "frontal":
        spread = 44 if behavior == "overfilled" else 0
        top = 132 if behavior == "overfilled" else 184
        thickness = 226 if behavior == "overfilled" else 170
        if behavior == "partially_revealed":
            top, thickness = 226, 184
        left, right, bottom = 250 - spread, 790 + spread, 832
        elements = [path(f"M {148 - spread} 250 L 260 191 L 818 211 L {876 + spread} 804 L 161 858 Z", BINDING)]
        elements.append(path(f"M {148 - spread} 296 L 218 239 L 272 294 L 218 349 L 274 406 L 217 464 L 276 523 L 217 584 L 280 647 L {158 - spread} 739 Z", CONTAINER))
        elements.append(path(f"M {872 + spread} 304 L 808 244 L 755 299 L 812 356 L 754 415 L 816 477 L 754 541 L 820 607 L 758 676 L {874 + spread} 749 Z", CONTAINER))
        if behavior == "partially_revealed":
            elements.append(path("M 775 264 L 897 303 L 886 756 L 803 715 Z", CONTAINER))
            elements.append(path("M 336 112 C 460 83 681 109 786 82 L 803 516 C 690 546 459 524 349 551 Z", PAPER))
        elements.extend(front_packet(left=left, top=top, right=right, bottom=bottom, thickness=thickness, swell=24 if behavior == "overfilled" else 4, lean=4))
        elements.append(path(f"M {159 - spread} 710 Q 286 674 431 719 L 394 849 L {158 - spread} 858 Z", CONTAINER))
        return elements
    else:
        depth = {"compressed": 138, "overfilled": 206, "partially_revealed": 164}[behavior]
        coords = {
            "compressed": ((248, 242), (728, 145), (822, 608), (320, 728)),
            "overfilled": ((205, 171), (760, 65), (871, 604), (285, 752)),
            "partially_revealed": ((258, 291), (735, 190), (832, 628), (326, 754)),
        }[behavior]
        elements = [polygon([(159, 316), (708, 171), (884, 665), (291, 865)], BINDING)]
        elements.append(path("M 742 185 L 811 218 L 775 275 L 842 310 L 802 370 L 868 408 L 824 472 L 888 514 L 839 582 L 887 625 L 856 716 L 774 669 Z", CONTAINER))
        if behavior == "partially_revealed":
            elements.append(polygon([(785, 243), (894, 276), (896, 728), (839, 692)], CONTAINER))
            elements.append(path("M 314 119 C 438 78 652 91 758 54 L 840 469 C 724 509 500 500 382 536 Z", PAPER))
        elements.extend(perspective_packet(top_left=coords[0], top_right=coords[1], bottom_right=coords[2], bottom_left=coords[3], depth=depth, swell=22 if behavior == "overfilled" else 0))
        elements.append(projected_lower_plane(top_left=coords[0], top_right=coords[1], bottom_right=coords[2], bottom_left=coords[3], start=0.72, fill=CONTAINER, extension=18))
        return elements


def four_flap_chemise(pose: str, behavior: str) -> list[str]:
    if pose == "frontal":
        dimensions = {
            "compressed": (268, 193, 785, 824, 158, 0),
            "overfilled": (224, 143, 822, 840, 218, 26),
            "partially_revealed": (268, 238, 796, 836, 174, 6),
        }
        left, top, right, bottom, thickness, swell = dimensions[behavior]
        elements = [path("M 161 220 L 844 203 L 858 848 L 152 853 Z", BINDING)]
        if behavior == "partially_revealed":
            elements.append(path("M 798 273 L 900 226 L 894 742 L 806 704 Z", CONTAINER))
            elements.append(path("M 345 121 C 472 86 684 111 789 82 L 806 514 C 691 547 472 524 358 554 Z", PAPER))
        elements.extend(front_packet(left=left, top=top, right=right, bottom=bottom, thickness=thickness, swell=swell, lean=5))
        elements.append(path(f"M 157 294 L {left + 86} 343 L {left + 75} 718 L 154 814 Z", CONTAINER))
        elements.append(path(f"M {left + 4} {bottom - 47} L {left + 157} {bottom - 164} L {right - 58} {bottom - 151} L {right + 31} {bottom - 4} L {left + 151} {bottom + 25} Z", CONTAINER))
        return elements
    else:
        depth = {"compressed": 140, "overfilled": 204, "partially_revealed": 162}[behavior]
        coords = {
            "compressed": ((266, 246), (728, 150), (824, 603), (329, 729)),
            "overfilled": ((222, 175), (758, 65), (876, 610), (286, 759)),
            "partially_revealed": ((276, 292), (735, 194), (832, 628), (333, 758)),
        }[behavior]
        elements = [polygon([(155, 340), (703, 182), (884, 672), (281, 872)], BINDING)]
        if behavior == "partially_revealed":
            elements.append(polygon([(777, 233), (900, 249), (895, 721), (838, 685)], CONTAINER))
            elements.append(path("M 310 116 C 435 77 650 88 758 52 L 841 469 C 724 511 499 500 380 538 Z", PAPER))
        elements.extend(perspective_packet(top_left=coords[0], top_right=coords[1], bottom_right=coords[2], bottom_left=coords[3], depth=depth, swell=20 if behavior == "overfilled" else 0))
        elements.append(polygon([(157, 395), (326, 417), (357, 789), (286, 861)], CONTAINER))
        elements.append(polygon([(293, 788), (441, 676), (774, 612), (872, 710), (452, 878)], CONTAINER))
        return elements


def sewn_offprints(pose: str, behavior: str) -> list[str]:
    if pose == "frontal":
        fan = 7 if behavior == "overfilled" else 4
        top = 144 if behavior == "overfilled" else 188
        thickness = 218 if behavior == "overfilled" else 168
        if behavior == "partially_revealed":
            top, thickness = 246, 176
        elements = [
            group([path("M 247 199 C 370 166 667 190 790 158 L 814 750 C 684 783 374 760 248 792 Z", PAGE_EDGE)], f"rotate({-fan} 512 512)"),
            group([path("M 257 190 C 380 160 681 185 801 151 L 822 754 C 693 788 381 765 257 797 Z", PAPER)], f"rotate({fan * 0.7:.1f} 512 512)"),
        ]
        if behavior == "partially_revealed":
            elements.append(path("M 335 104 C 457 76 687 99 792 70 L 811 515 C 696 544 461 522 348 550 Z", PAPER))
        elements.extend(front_packet(left=246, top=top, right=804, bottom=836, thickness=thickness, swell=18 if behavior == "overfilled" else 4, lean=4))
        elements.append(path("M 216 255 Q 256 220 315 249 L 311 576 Q 263 610 216 571 Z", BINDING))
        elements.append(path("M 238 319 L 307 307 L 306 353 L 235 366 Z M 232 427 L 304 414 L 303 461 L 228 475 Z M 224 535 L 299 521 L 299 568 L 219 584 Z", PAGE_EDGE))
        return elements
    else:
        depth = {"compressed": 142, "overfilled": 210, "partially_revealed": 166}[behavior]
        coords = {
            "compressed": ((272, 235), (735, 142), (826, 600), (334, 725)),
            "overfilled": ((220, 164), (758, 61), (878, 596), (289, 748)),
            "partially_revealed": ((281, 290), (739, 191), (836, 622), (340, 752)),
        }[behavior]
        elements = [polygon([(229, 271), (710, 155), (852, 627), (317, 790)], PAGE_EDGE)]
        if behavior == "overfilled":
            elements.extend([polygon([(238, 205), (739, 101), (869, 604), (315, 754)], PAPER), polygon([(258, 151), (759, 63), (890, 582), (342, 731)], PAGE_EDGE)])
        if behavior == "partially_revealed":
            elements.append(path("M 317 111 C 438 74 650 87 759 50 L 842 462 C 724 505 501 496 381 534 Z", PAPER))
        elements.extend(perspective_packet(top_left=coords[0], top_right=coords[1], bottom_right=coords[2], bottom_left=coords[3], depth=depth, swell=20 if behavior == "overfilled" else 0))
        elements.append(polygon([(200, 318), (292, 278), (338, 523), (241, 573)], BINDING))
        elements.append(path("M 227 357 L 307 328 L 316 374 L 235 404 Z M 249 459 L 326 430 L 335 476 L 258 507 Z M 271 559 L 344 532 L 353 578 L 280 607 Z", PAGE_EDGE))
        return elements


def pressboard_file(pose: str, behavior: str) -> list[str]:
    if pose == "frontal":
        dimensions = {
            "compressed": (248, 211, 797, 820, 184, 0),
            "overfilled": (215, 158, 825, 842, 250, 30),
            "partially_revealed": (263, 260, 806, 838, 194, 6),
        }
        left, top, right, bottom, thickness, swell = dimensions[behavior]
        elements = [path("M 193 237 L 789 197 L 850 823 L 226 873 Z", BINDING)]
        if behavior == "partially_revealed":
            elements.append(path("M 170 128 L 716 88 L 760 389 L 198 443 Z", CONTAINER))
            elements.append(path("M 342 120 C 465 85 677 103 787 73 L 811 514 C 694 548 469 529 354 558 Z", PAPER))
        elements.extend(front_packet(left=left, top=top, right=right, bottom=bottom, thickness=thickness, swell=swell, lean=7))
        top_cover = "M 179 199 L 719 163 L 754 389 L 206 439 Z" if behavior != "overfilled" else "M 160 186 L 708 142 L 742 357 L 185 413 Z"
        elements.append(path(top_cover, CONTAINER))
        elements.append(path(f"M {left - 4} {bottom - 236} L {right + 22} {bottom - 270} L {right + 46} {bottom - 39} L {left + 8} {bottom - 6} Z", CONTAINER))
        return [group(elements, "rotate(-1.5 512 512)")]
    else:
        depth = {"compressed": 164, "overfilled": 228, "partially_revealed": 186}[behavior]
        coords = {
            "compressed": ((270, 235), (730, 139), (828, 591), (334, 719)),
            "overfilled": ((216, 157), (757, 54), (880, 590), (284, 744)),
            "partially_revealed": ((279, 289), (737, 188), (837, 617), (339, 748)),
        }[behavior]
        elements = [polygon([(158, 330), (706, 174), (886, 666), (280, 875)], BINDING)]
        if behavior == "partially_revealed":
            elements.append(polygon([(132, 155), (649, 29), (735, 333), (188, 486)], CONTAINER))
            elements.append(path("M 307 112 C 432 72 648 84 756 46 L 842 455 C 724 500 497 491 378 531 Z", PAPER))
        elements.extend(perspective_packet(top_left=coords[0], top_right=coords[1], bottom_right=coords[2], bottom_left=coords[3], depth=depth, swell=24 if behavior == "overfilled" else 0))
        top_cover = [(168, 277), (690, 149), (740, 345), (207, 488)] if behavior != "overfilled" else [(145, 266), (682, 130), (728, 312), (182, 461)]
        elements.append(polygon(top_cover, CONTAINER))
        elements.append(projected_lower_plane(top_left=coords[0], top_right=coords[1], bottom_right=coords[2], bottom_left=coords[3], start=0.62, fill=CONTAINER, extension=28))
        return elements


def study_records() -> list[Study]:
    records: list[Study] = []
    identifier = 1
    for family, intended, risk in FAMILIES:
        for pose, behavior in VARIANTS:
            records.append(
                Study(
                    id=f"F{identifier:02d}",
                    family=family,
                    pose=pose,
                    behavior=behavior,
                    intended_reading=intended,
                    principal_risk=risk,
                    value_masses=4,
                )
            )
            identifier += 1
    return records


def geometry_for(study: Study) -> list[str]:
    if study.family == "treasury_tag_dossier":
        return treasury_dossier(study.pose, study.behavior)
    if study.family == "accordion_expansion_folder":
        return accordion_folder(study.pose, study.behavior)
    if study.family == "four_flap_archival_chemise":
        return four_flap_chemise(study.pose, study.behavior)
    if study.family == "sewn_offprint_fascicle":
        return sewn_offprints(study.pose, study.behavior)
    if study.family == "pressboard_compressor_file":
        return pressboard_file(study.pose, study.behavior)
    raise ValueError(f"Unknown family: {study.family}")


def expected_sources(records: list[Study]) -> tuple[dict[Path, str], str]:
    sources = {
        STUDIES_DIR / f"{study.id}.svg": svg_document(study.id, geometry_for(study))
        for study in records
    }
    register = json.dumps(
        {
            "schema_version": 1,
            "phase": "achromatic_divergence",
            "candidate_count": len(records),
            "blind_order": BLIND_ORDER,
            "value_palette": [PAPER, PAGE_EDGE, CONTAINER, BINDING],
            "studies": [asdict(study) for study in records],
        },
        indent=2,
        sort_keys=True,
    ) + "\n"
    return sources, register


def write_or_verify_sources(records: list[Study], *, write: bool) -> dict[str, str]:
    sources, register = expected_sources(records)
    STUDIES_DIR.mkdir(parents=True, exist_ok=True)
    if write:
        for source, content in sources.items():
            source.write_text(content, encoding="utf-8")
        REGISTER_PATH.write_text(register, encoding="utf-8")
    else:
        for source, expected in sources.items():
            if not source.is_file() or source.read_text(encoding="utf-8") != expected:
                raise ValueError(f"Tracked study differs from deliberate source model: {source}")
        if not REGISTER_PATH.is_file() or REGISTER_PATH.read_text(encoding="utf-8") != register:
            raise ValueError("study-register.json differs from the deliberate source model")

    extra = sorted(path.name for path in STUDIES_DIR.glob("F*.svg") if path not in sources)
    if extra:
        raise ValueError(f"Unexpected achromatic study sources: {extra}")

    hashes: dict[str, str] = {}
    for source in sorted(sources):
        validate_svg(source)
        hashes[source.stem] = sha256_path(source)
    return hashes


def validate_svg(source: Path) -> None:
    root = ET.parse(source).getroot()
    if root.tag.rsplit("}", 1)[-1] != "svg" or root.attrib.get("viewBox") != "0 0 1024 1024":
        raise ValueError(f"Invalid SVG canvas: {source}")
    text = source.read_text(encoding="utf-8")
    forbidden = ["linearGradient", "radialGradient", "filter", "mask", "clipPath", "image", "text"]
    for token in forbidden:
        if f"<{token}" in text:
            raise ValueError(f"Forbidden SVG element <{token}> in {source}")
    colors = {
        value.upper()
        for element in root.iter()
        for key, value in element.attrib.items()
        if key in {"fill", "stroke"} and value.startswith("#")
    }
    if not colors.issubset({color.upper() for color in ALLOWED_COLORS}):
        raise ValueError(f"Unexpected color values in {source}: {sorted(colors)}")
    for color in colors:
        if not (color[1:3] == color[3:5] == color[5:7]):
            raise ValueError(f"Non-achromatic artwork value in {source}: {color}")


def render_sources(records: list[Study], output_dir: Path) -> dict[str, Path]:
    render_dir = output_dir / "rendered"
    render_dir.mkdir(parents=True, exist_ok=True)
    rendered: dict[str, Path] = {}
    for study in records:
        source = STUDIES_DIR / f"{study.id}.svg"
        destination = render_dir / f"{study.id}.png"
        if destination.exists():
            destination.unlink()
        subprocess.run(
            ["/usr/bin/sips", "-s", "format", "png", str(source), "--out", str(destination)],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        with Image.open(destination) as image:
            if image.size != (1024, 1024):
                raise ValueError(f"Unexpected rendered size for {study.id}: {image.size}")
            alpha = image.convert("RGBA").getchannel("A").point(lambda value: 255 if value > 16 else 0)
            bounds = alpha.getbbox()
            if bounds is None:
                raise ValueError(f"Empty rendered study: {study.id}")
            left, top, right, bottom = bounds
            margin = min(left, top, 1024 - right, 1024 - bottom)
            if margin < MIN_SAFE_MARGIN:
                raise ValueError(f"{study.id} violates the {MIN_SAFE_MARGIN}px source safe area: {bounds}")
        rendered[study.id] = destination
    return rendered


def actual_size_icon(image: Image.Image, size: int) -> Image.Image:
    return image.resize((size, size), Image.Resampling.LANCZOS)


def draw_icon_set(
    canvas: Image.Image,
    image: Image.Image,
    *,
    box: tuple[int, int, int, int],
    background: str,
) -> None:
    x0, y0, x1, y1 = box
    draw = ImageDraw.Draw(canvas)
    draw.rounded_rectangle(box, radius=22, fill=background)
    large = actual_size_icon(image, 128)
    canvas.alpha_composite(large, (x0 + (x1 - x0 - 128) // 2, y0 + 34))
    sizes = [64, 32, 16]
    total = sum(sizes) + 28 * (len(sizes) - 1)
    cursor = x0 + (x1 - x0 - total) // 2
    baseline = y0 + 218
    for size in sizes:
        icon = actual_size_icon(image, size)
        canvas.alpha_composite(icon, (cursor, baseline + (64 - size) // 2))
        cursor += size + 28


def render_blind_review(rendered: dict[str, Path], destination: Path) -> None:
    canvas = Image.new("RGBA", (3000, 2780), BOARD_BG)
    draw = ImageDraw.Draw(canvas)
    draw.text((70, 46), "ROUND 1 · ACHROMATIC DIVERGENCE", font=font(25, "Semibold"), fill=SECONDARY)
    draw.text((70, 85), "Blind form review · all 30 studies", font=font(54, "Bold"), fill=INK)
    draw.text(
        (70, 153),
        "Coded only · exact 128 / 64 / 32 / 16 px previews · matched light and dark fields",
        font=font(28, "Regular"),
        fill=SECONDARY,
    )

    margin_x = 60
    top = 220
    gap_x = 20
    gap_y = 20
    card_width = 560
    card_height = 400
    id_font = font(28, "Semibold")
    for index, study_id in enumerate(BLIND_ORDER):
        column = index % 5
        row = index // 5
        x = margin_x + column * (card_width + gap_x)
        y = top + row * (card_height + gap_y)
        draw.rounded_rectangle(
            (x, y, x + card_width, y + card_height),
            radius=26,
            fill=CARD_BG,
            outline=HAIRLINE,
            width=2,
        )
        label_width = draw.textlength(study_id, font=id_font)
        draw.text((x + (card_width - label_width) / 2, y + 14), study_id, font=id_font, fill=INK)
        with Image.open(rendered[study_id]) as source:
            image = source.convert("RGBA")
        draw_icon_set(canvas, image, box=(x + 16, y + 56, x + 276, y + 382), background=LIGHT_FIELD)
        draw_icon_set(canvas, image, box=(x + 284, y + 56, x + 544, y + 382), background=DARK_FIELD)

    draw.text(
        (70, 2732),
        "Record the immediate object reading before consulting the construction register.",
        font=font(23, "Medium"),
        fill=SECONDARY,
    )
    canvas.convert("RGB").save(destination, format="PNG", optimize=True, compress_level=9)


def render_32px_wall(rendered: dict[str, Path], destination: Path) -> None:
    canvas = Image.new("RGBA", (1800, 920), BOARD_BG)
    draw = ImageDraw.Draw(canvas)
    draw.text((54, 37), "32 PX RECOGNITION WALL", font=font(24, "Semibold"), fill=SECONDARY)
    draw.text((54, 74), "Immediate reading at Dock-scale density", font=font(44, "Bold"), fill=INK)
    id_font = font(20, "Semibold")
    for index, study_id in enumerate(BLIND_ORDER):
        column = index % 10
        row = index // 10
        x = 48 + column * 174
        y = 160 + row * 238
        draw.rounded_rectangle((x, y, x + 160, y + 214), radius=20, fill=CARD_BG, outline=HAIRLINE, width=2)
        label_width = draw.textlength(study_id, font=id_font)
        draw.text((x + (160 - label_width) / 2, y + 14), study_id, font=id_font, fill=INK)
        with Image.open(rendered[study_id]) as source:
            icon = actual_size_icon(source.convert("RGBA"), 32)
        draw.rounded_rectangle((x + 18, y + 54, x + 74, y + 110), radius=12, fill=LIGHT_FIELD)
        canvas.alpha_composite(icon, (x + 30, y + 66))
        draw.rounded_rectangle((x + 86, y + 54, x + 142, y + 110), radius=12, fill=DARK_FIELD)
        canvas.alpha_composite(icon, (x + 98, y + 66))
        draw.rounded_rectangle((x + 18, y + 126, x + 142, y + 196), radius=14, fill=LIGHT_FIELD)
        canvas.alpha_composite(icon, (x + 64, y + 145))
    canvas.convert("RGB").save(destination, format="PNG", optimize=True, compress_level=9)


def promoted_review_manifest(
    *,
    source_hashes: dict[str, str],
    review_path: Path,
    wall_path: Path,
) -> dict[str, object]:
    return {
        "schema_version": 1,
        "phase": "achromatic_divergence",
        "candidate_count": 30,
        "blind_order": BLIND_ORDER,
        "renderer_sha256": sha256_path(Path(__file__).resolve()),
        "register_sha256": sha256_path(REGISTER_PATH),
        "source_sha256": source_hashes,
        "boards": [
            {
                "filename": review_path.name,
                "size": list(Image.open(review_path).size),
                "sha256": sha256_path(review_path),
            },
            {
                "filename": wall_path.name,
                "size": list(Image.open(wall_path).size),
                "sha256": sha256_path(wall_path),
            },
        ],
    }


def promote_or_verify_review(
    *,
    manifest: dict[str, object],
    review_path: Path,
    wall_path: Path,
    promote: bool,
) -> None:
    manifest_path = PROMOTED_REVIEW_DIR / "review-manifest.json"
    expected_manifest = json.dumps(manifest, indent=2, sort_keys=True) + "\n"
    promoted = {
        PROMOTED_REVIEW_DIR / review_path.name: review_path,
        PROMOTED_REVIEW_DIR / wall_path.name: wall_path,
    }
    if promote:
        PROMOTED_REVIEW_DIR.mkdir(parents=True, exist_ok=True)
        for destination, source in promoted.items():
            shutil.copyfile(source, destination)
        manifest_path.write_text(expected_manifest, encoding="utf-8")
        return

    if not PROMOTED_REVIEW_DIR.exists():
        return
    if not manifest_path.is_file() or manifest_path.read_text(encoding="utf-8") != expected_manifest:
        raise ValueError("Tracked review manifest is stale; rerun with --promote-review after deliberate review")
    for destination, source in promoted.items():
        if not destination.is_file() or sha256_path(destination) != sha256_path(source):
            raise ValueError(f"Tracked gate board is stale: {destination}")


def main() -> int:
    args = parse_args()
    output_dir = args.output_dir.resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    records = study_records()
    if len(records) != 30 or {record.id for record in records} != {f"F{index:02d}" for index in range(1, 31)}:
        raise ValueError("The achromatic matrix must contain exactly F01 through F30")
    if len(BLIND_ORDER) != 30 or set(BLIND_ORDER) != {record.id for record in records}:
        raise ValueError("Blind review order must contain every candidate exactly once")

    source_hashes = write_or_verify_sources(records, write=args.write_sources)
    if args.verify_only:
        print("Verified 30 editable achromatic SVG studies and the controlled register.")
        return 0

    rendered = render_sources(records, output_dir)
    review_path = output_dir / "blind-review-all-sizes.png"
    wall_path = output_dir / "blind-32px-wall.png"
    render_blind_review(rendered, review_path)
    render_32px_wall(rendered, wall_path)
    review_manifest = promoted_review_manifest(
        source_hashes=source_hashes,
        review_path=review_path,
        wall_path=wall_path,
    )
    promote_or_verify_review(
        manifest=review_manifest,
        review_path=review_path,
        wall_path=wall_path,
        promote=args.promote_review,
    )
    report = {
        "schema_version": 1,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "renderer": report_path(Path(__file__).resolve()),
        "renderer_sha256": sha256_path(Path(__file__).resolve()),
        "register": report_path(REGISTER_PATH),
        "register_sha256": sha256_path(REGISTER_PATH),
        "candidate_count": len(records),
        "blind_order": BLIND_ORDER,
        "source_sha256": source_hashes,
        "rendered_sha256": {study_id: sha256_path(path_) for study_id, path_ in sorted(rendered.items())},
        "boards": [
            {
                "path": report_path(review_path),
                "size": list(Image.open(review_path).size),
                "sha256": sha256_path(review_path),
            },
            {
                "path": report_path(wall_path),
                "size": list(Image.open(wall_path).size),
                "sha256": sha256_path(wall_path),
            },
        ],
    }
    (output_dir / "study-integrity-report.json").write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(f"Wrote 30 SVG studies and 2 blind review boards to {output_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
