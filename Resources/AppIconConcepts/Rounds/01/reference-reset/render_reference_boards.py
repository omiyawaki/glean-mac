#!/usr/bin/env python3
"""Render the three Round 1 reference-reset boards.

This script is deliberately a board/layout tool. It does not generate app-icon
candidates. Remote evidence is cached under .build and verified against hashes
recorded in reference-sources.json; no third-party image is copied into Git.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import platform
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

try:
    from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageOps
except ImportError as exc:  # pragma: no cover - environment guidance
    raise SystemExit(
        "Pillow is required. Use the bundled Codex workspace Python described "
        "in Resources/AppIconConcepts/Rounds/01/README.md."
    ) from exc


SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parents[4]
MANIFEST_PATH = SCRIPT_DIR / "reference-sources.json"
DEFAULT_OUTPUT = REPO_ROOT / ".build/icon-design/round-01/reference-reset"
FONT_PATH = Path("/System/Library/Fonts/SFNS.ttf")

INK = "#17181B"
SECONDARY = "#62656B"
MUTED = "#898C91"
BOARD_BG = "#EAE9E5"
CARD_BG = "#FCFCFB"
STAGE_BG = "#F2F1EE"
HAIRLINE = "#D3D1CB"
OFFICIAL = "#24262A"
LOCAL = "#74777D"
CAUTION = "#A64038"
CAUTION_BG = "#F6E8E5"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=DEFAULT_OUTPUT,
        help="Ignored build directory for boards and cached evidence.",
    )
    parser.add_argument(
        "--offline",
        action="store_true",
        help="Do not download missing remote evidence.",
    )
    parser.add_argument(
        "--refresh",
        action="store_true",
        help="Refresh the specific cached evidence used by this renderer.",
    )
    parser.add_argument(
        "--verify-only",
        action="store_true",
        help="Resolve and validate evidence without writing boards.",
    )
    return parser.parse_args()


def sf_font(size: int, weight: str = "Regular") -> ImageFont.FreeTypeFont:
    font = ImageFont.truetype(str(FONT_PATH), size=size)
    try:
        font.set_variation_by_name(weight)
    except (AttributeError, OSError):
        pass
    return font


def sha256_path(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def sha256_tree(path: Path) -> str:
    """Hash a source directory by relative path and file content."""

    if path.is_file():
        return sha256_path(path)
    digest = hashlib.sha256()
    files = sorted(child for child in path.rglob("*") if child.is_file())
    for child in files:
        relative = child.relative_to(path).as_posix().encode("utf-8")
        digest.update(relative)
        digest.update(b"\0")
        digest.update(bytes.fromhex(sha256_path(child)))
    return digest.hexdigest()


def load_manifest() -> dict:
    with MANIFEST_PATH.open("r", encoding="utf-8") as handle:
        manifest = json.load(handle)
    validate_manifest(manifest)
    return manifest


def validate_manifest(manifest: dict) -> None:
    if manifest.get("schema_version") != 2:
        raise ValueError("reference-sources.json must use schema version 2")
    if not manifest.get("local_apple_evidence_os"):
        raise ValueError("local_apple_evidence_os must pin the local icon evidence")

    expected = {
        "physical_objects": (12, "REF-O"),
        "apple_craft": (12, "REF-A"),
        "anti_references": (12, "REF-X"),
    }
    all_ids: list[str] = []
    for section, (count, prefix) in expected.items():
        entries = manifest.get(section, [])
        if len(entries) != count:
            raise ValueError(f"{section} must contain {count} entries, found {len(entries)}")
        for entry in entries:
            reference_id = entry.get("id", "")
            if not reference_id.startswith(prefix):
                raise ValueError(f"Unexpected ID {reference_id!r} in {section}")
            all_ids.append(reference_id)
            if section == "physical_objects" and not entry.get("page_url"):
                raise ValueError(f"{reference_id} is missing source attribution")
            if section in {"physical_objects", "apple_craft"}:
                if not entry.get("study") or not entry.get("avoid"):
                    raise ValueError(f"{reference_id} must separate study and avoid notes")
            if entry.get("asset_url") and not entry.get("asset_sha256"):
                raise ValueError(f"{reference_id} must pin its remote asset hash")
            if entry.get("local_app"):
                required = {"local_asset", "local_asset_sha256", "rendered_sha256"}
                missing = sorted(required.difference(entry))
                if missing:
                    raise ValueError(f"{reference_id} is missing local evidence pins: {missing}")
            if section == "apple_craft" and not entry.get("source_tier"):
                raise ValueError(f"{reference_id} must declare its evidence tier")
    if len(set(all_ids)) != len(all_ids):
        raise ValueError("Reference IDs must be unique")

    controls = manifest.get("apple_collision_controls", [])
    if len(controls) != 6:
        raise ValueError(f"apple_collision_controls must contain 6 entries, found {len(controls)}")
    control_ids = [entry.get("id", "") for entry in controls]
    if any(not value.startswith("CTRL-") for value in control_ids):
        raise ValueError("Every collision control must have a stable CTRL-* ID")
    if len(set(control_ids)) != len(control_ids):
        raise ValueError("Collision-control IDs must be unique")
    for entry in controls:
        if entry.get("asset_url") and not entry.get("asset_sha256"):
            raise ValueError(f"{entry['id']} must pin its remote asset hash")
        if entry.get("local_app"):
            required = {"local_asset", "local_asset_sha256", "rendered_sha256"}
            missing = sorted(required.difference(entry))
            if missing:
                raise ValueError(f"{entry['id']} is missing local evidence pins: {missing}")


def repo_path(value: str) -> Path:
    path = Path(value)
    return path if path.is_absolute() else REPO_ROOT / path


def ensure_local_asset(value: str) -> Path:
    path = repo_path(value)
    if not path.exists():
        raise FileNotFoundError(f"Missing local evidence: {path}")
    return path


def cache_suffix(url: str) -> str:
    suffix = Path(urlsplit(url).path).suffix.lower()
    if suffix in {".jpeg", ".jpe"}:
        return ".jpg"
    if suffix in {".jpg", ".png", ".webp"}:
        return suffix
    return ".asset"


def resolve_remote_asset(
    entry: dict,
    cache_dir: Path,
    *,
    offline: bool,
    refresh: bool,
    report: list[dict],
) -> Path:
    cache_dir.mkdir(parents=True, exist_ok=True)
    url = entry["asset_url"]
    path = cache_dir / f"{entry['id']}{cache_suffix(url)}"
    expected = entry.get("asset_sha256")

    if refresh and path.exists():
        path.unlink()

    if not path.exists():
        if offline:
            raise FileNotFoundError(f"Offline cache miss for {entry['id']}: {path}")
        temporary = path.with_suffix(path.suffix + ".download")
        try:
            subprocess.run(
                [
                    "/usr/bin/curl",
                    "--fail",
                    "--location",
                    "--silent",
                    "--show-error",
                    "--user-agent",
                    "Mozilla/5.0 GleanIconReferenceBoard/1.0",
                    "--output",
                    str(temporary),
                    url,
                ],
                check=True,
            )
            temporary.replace(path)
        finally:
            if temporary.exists():
                temporary.unlink()

    actual = sha256_path(path)
    if expected and actual != expected:
        raise ValueError(
            f"Hash mismatch for {entry['id']}: expected {expected}, found {actual}. "
            "Review the source before updating the register."
        )
    report.append(
        {
            "id": entry["id"],
            "cache_path": str(path.relative_to(REPO_ROOT)),
            "sha256": actual,
            "source_url": url,
        }
    )
    return path


def open_rgba(path: Path) -> Image.Image:
    with Image.open(path) as image:
        image.load()
        return image.convert("RGBA")


def apply_asset_crop(entry: dict, image: Image.Image) -> Image.Image:
    crop = entry.get("asset_crop")
    if not crop:
        return image
    if len(crop) != 4 or any(not isinstance(value, int) for value in crop):
        raise ValueError(f"{entry['id']} asset_crop must contain four integer bounds")
    x0, y0, x1, y1 = crop
    if not (0 <= x0 < x1 <= image.width and 0 <= y0 < y1 <= image.height):
        raise ValueError(
            f"{entry['id']} asset_crop {crop} is outside {image.width}×{image.height}"
        )
    return image.crop((x0, y0, x1, y1))


def render_app_icon(
    entry: dict,
    cache_dir: Path,
    refresh: bool,
    report: list[dict],
) -> Image.Image:
    """Resolve the icon macOS actually displays, including asset-catalog icons."""

    app = ensure_local_asset(entry["local_app"])
    source_asset = ensure_local_asset(entry["local_asset"])
    source_hash = sha256_path(source_asset)
    if source_hash != entry["local_asset_sha256"]:
        raise ValueError(
            f"Local asset hash mismatch for {entry['id']}: expected "
            f"{entry['local_asset_sha256']}, found {source_hash}. Re-review after the OS update."
        )
    icon_dir = cache_dir / "app-icons"
    icon_dir.mkdir(parents=True, exist_ok=True)
    key = entry.get("id", entry["title"]).replace(" ", "-")
    output = icon_dir / f"{key}.png"
    if refresh and output.exists():
        output.unlink()
    if not output.exists():
        app_literal = str(app).replace("\\", "\\\\").replace('"', '\\"')
        output_literal = str(output).replace("\\", "\\\\").replace('"', '\\"')
        swift = (
            "import AppKit; import Foundation; "
            f'let image = NSWorkspace.shared.icon(forFile: "{app_literal}"); '
            "image.size = NSSize(width: 512, height: 512); "
            "guard let tiff = image.tiffRepresentation, "
            "let rep = NSBitmapImageRep(data: tiff), "
            "let data = rep.representation(using: .png, properties: [:]) "
            "else { exit(1) }; "
            f'try data.write(to: URL(fileURLWithPath: "{output_literal}"))'
        )
        subprocess.run(
            ["/usr/bin/xcrun", "swift", "-e", swift],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    rendered_hash = sha256_path(output)
    if rendered_hash != entry["rendered_sha256"]:
        raise ValueError(
            f"Rendered icon hash mismatch for {entry['id']}: expected "
            f"{entry['rendered_sha256']}, found {rendered_hash}. Re-review after the OS update."
        )
    report.append(
        {
            "id": entry["id"],
            "app_path": str(app),
            "source_asset": str(source_asset),
            "source_asset_sha256": source_hash,
            "rendered_path": str(output.relative_to(REPO_ROOT)),
            "rendered_sha256": rendered_hash,
        }
    )
    return open_rgba(output)


def trim_flat_border(image: Image.Image) -> Image.Image:
    """Trim broad, nearly uniform catalog backgrounds without altering photos."""

    rgb = image.convert("RGB")
    corners = [
        rgb.getpixel((0, 0)),
        rgb.getpixel((rgb.width - 1, 0)),
        rgb.getpixel((0, rgb.height - 1)),
        rgb.getpixel((rgb.width - 1, rgb.height - 1)),
    ]
    spread = max(
        abs(a[channel] - b[channel])
        for a in corners
        for b in corners
        for channel in range(3)
    )
    if spread > 24:
        return image

    background = tuple(sum(pixel[channel] for pixel in corners) // 4 for channel in range(3))
    difference = ImageChops.difference(rgb, Image.new("RGB", rgb.size, background)).convert("L")
    threshold = difference.point(lambda value: 255 if value > 13 else 0)
    bounds = threshold.getbbox()
    if not bounds:
        return image
    x0, y0, x1, y1 = bounds
    if (x1 - x0) * (y1 - y0) < image.width * image.height * 0.04:
        return image
    pad_x = max(4, int((x1 - x0) * 0.05))
    pad_y = max(4, int((y1 - y0) * 0.05))
    return image.crop(
        (
            max(0, x0 - pad_x),
            max(0, y0 - pad_y),
            min(image.width, x1 + pad_x),
            min(image.height, y1 + pad_y),
        )
    )


def stage_image(image: Image.Image, size: tuple[int, int]) -> Image.Image:
    clean = trim_flat_border(image)
    stage = Image.new("RGBA", size, STAGE_BG)
    fitted = ImageOps.contain(clean, size, Image.Resampling.LANCZOS)
    stage.alpha_composite(fitted, ((size[0] - fitted.width) // 2, (size[1] - fitted.height) // 2))
    return stage


def paste_rounded(
    canvas: Image.Image,
    image: Image.Image,
    box: tuple[int, int, int, int],
    radius: int,
) -> None:
    x0, y0, x1, y1 = box
    fitted = stage_image(image, (x1 - x0, y1 - y0))
    mask = Image.new("L", fitted.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, fitted.width, fitted.height), radius=radius, fill=255)
    canvas.paste(fitted, (x0, y0), mask)


def render_svg_crop(
    entry: dict,
    cache_dir: Path,
    report: list[dict],
) -> Image.Image:
    source = ensure_local_asset(entry["local_asset"])
    render_dir = cache_dir / "svg"
    render_dir.mkdir(parents=True, exist_ok=True)
    rendered = render_dir / f"{entry['id']}.png"
    if rendered.exists():
        rendered.unlink()
    subprocess.run(
        ["/usr/bin/sips", "-s", "format", "png", str(source), "--out", str(rendered)],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    report.append(
        {
            "id": entry["id"],
            "kind": "svg_crop",
            "source_path": str(source.relative_to(REPO_ROOT)),
            "source_sha256": sha256_path(source),
            "rendered_path": str(rendered.relative_to(REPO_ROOT)),
            "rendered_sha256": sha256_path(rendered),
            "source_size": entry["source_size"],
            "source_box": entry["source_box"],
        }
    )
    image = open_rgba(rendered)
    source_width, source_height = entry["source_size"]
    box_x, box_y, box_width, box_height = entry["source_box"]
    scale_x = image.width / source_width
    scale_y = image.height / source_height
    crop_box = (
        round(box_x * scale_x),
        round(box_y * scale_y),
        round((box_x + box_width) * scale_x),
        round((box_y + box_height) * scale_y),
    )
    return image.crop(crop_box)


def locate_icon_composer_tool() -> Path:
    candidates = [
        Path("/Applications/Icon Composer 2 Beta.app/Contents/Executables/ictool"),
        Path("/Applications/Xcode.app/Contents/Applications/Icon Composer.app/Contents/Executables/ictool"),
    ]
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    raise FileNotFoundError("Icon Composer ictool is unavailable")


def icon_composer_version(tool: Path) -> dict:
    result = subprocess.run([str(tool), "--version"], check=True, capture_output=True, text=True)
    return json.loads(result.stdout)


def render_icon_composer_renditions(
    entry: dict,
    cache_dir: Path,
    report: list[dict],
) -> Image.Image:
    source = ensure_local_asset(entry["local_asset"])
    tool = locate_icon_composer_tool()
    rendition_dir = cache_dir / "icon-composer" / entry["id"]
    rendition_dir.mkdir(parents=True, exist_ok=True)
    images: list[tuple[str, Image.Image]] = []
    outputs: list[dict] = []
    for name in entry["renditions"]:
        output = rendition_dir / f"{name}.png"
        if output.exists():
            output.unlink()
        subprocess.run(
            [
                str(tool),
                str(source),
                "--export-image",
                "--output-file",
                str(output),
                "--platform",
                "macOS",
                "--rendition",
                name,
                "--width",
                "512",
                "--height",
                "512",
                "--scale",
                "1",
                "--design-generation",
                "27",
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        outputs.append(
            {
                "rendition": name,
                "path": str(output.relative_to(REPO_ROOT)),
                "sha256": sha256_path(output),
            }
        )
        images.append((name, open_rgba(output)))

    report.append(
        {
            "id": entry["id"],
            "kind": "icon_composer_renditions",
            "source_path": str(source.relative_to(REPO_ROOT)),
            "source_sha256": sha256_tree(source),
            "tool_path": str(tool),
            "tool_sha256": sha256_path(tool),
            "tool_version": icon_composer_version(tool),
            "parameters": {
                "platform": "macOS",
                "width": 512,
                "height": 512,
                "scale": 1,
                "design_generation": 27,
            },
            "outputs": outputs,
        }
    )

    canvas = Image.new("RGBA", (900, 330), STAGE_BG)
    draw = ImageDraw.Draw(canvas)
    label_font = sf_font(26, "Semibold")
    for index, (name, image) in enumerate(images):
        thumb = ImageOps.contain(image, (250, 250), Image.Resampling.LANCZOS)
        x = 25 + index * 292 + (250 - thumb.width) // 2
        canvas.alpha_composite(thumb, (x, 10 + (250 - thumb.height) // 2))
        label_width = draw.textlength(name, font=label_font)
        draw.text((25 + index * 292 + (250 - label_width) / 2, 278), name, font=label_font, fill=SECONDARY)
    return canvas


def palette_diagram(entry: dict) -> Image.Image:
    canvas = Image.new("RGBA", (900, 330), STAGE_BG)
    draw = ImageDraw.Draw(canvas)
    labels = ["petrol + gold", "navy + gold", "cyan + orange", "blue + purple"]
    label_font = sf_font(24, "Medium")
    for index, (pair, label) in enumerate(zip(entry["pairs"], labels)):
        y = 24 + index * 75
        draw.rounded_rectangle((24, y, 206, y + 48), radius=20, fill=pair[0])
        draw.rounded_rectangle((178, y, 360, y + 48), radius=20, fill=pair[1])
        draw.text((400, y + 8), label, font=label_font, fill=INK)
        draw.line((14, y + 58, 370, y - 10), fill=CAUTION, width=10)
    return canvas


def rounded_primitive_diagram() -> Image.Image:
    canvas = Image.new("RGBA", (900, 330), STAGE_BG)
    draw = ImageDraw.Draw(canvas)
    shadow = "#C7C5C0"
    masses = [(110, 65, 420, 250), (270, 45, 580, 230), (430, 78, 740, 263)]
    for x0, y0, x1, y1 in masses:
        draw.rounded_rectangle((x0 + 18, y0 + 22, x1 + 18, y1 + 22), radius=58, fill=shadow)
        draw.rounded_rectangle((x0, y0, x1, y1), radius=58, fill="#E3E1DC", outline="#A9A6A0", width=4)
    draw.line((96, 285, 780, 45), fill=CAUTION, width=14)
    draw.line((100, 45, 784, 285), fill=CAUTION, width=14)
    return canvas


def apple_guidance_diagram() -> Image.Image:
    canvas = Image.new("RGBA", (900, 330), STAGE_BG)
    draw = ImageDraw.Draw(canvas)
    title = sf_font(23, "Semibold")
    small = sf_font(20, "Medium")

    draw.text((30, 76), "OVER / UNDER LAYERS", font=title, fill=INK)
    draw.rounded_rectangle((42, 132, 355, 178), radius=22, fill="#60646B")
    draw.rounded_rectangle((145, 112, 197, 262), radius=22, fill="#A7AAAF")
    draw.rounded_rectangle((42, 206, 355, 252), radius=22, fill="#3F4248")
    draw.rectangle((145, 132, 197, 178), fill="#A7AAAF")
    draw.rectangle((145, 206, 197, 252), fill="#3F4248")
    draw.text((30, 294), "CONTROL OVERLAP · 0:47:13", font=small, fill=SECONDARY)

    draw.line((450, 62, 450, 306), fill=HAIRLINE, width=3)
    draw.text((486, 76), "ALL-SURFACE GLASS", font=title, fill=INK)
    for index, alpha in enumerate((90, 130, 180)):
        layer = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
        layer_draw = ImageDraw.Draw(layer)
        x0 = 500 + index * 70
        y0 = 118 + index * 36
        layer_draw.rounded_rectangle(
            (x0, y0, x0 + 250, y0 + 94),
            radius=30,
            fill=(128, 133, 142, alpha),
            outline=(75, 79, 86, 210),
            width=4,
        )
        canvas.alpha_composite(layer)
    draw.line((482, 272, 842, 105), fill=CAUTION, width=9)
    draw.text((486, 294), "PHYSICAL ART MAY OPT OUT · 0:41:08", font=small, fill=SECONDARY)
    return canvas


def resolve_entry_image(
    entry: dict,
    cache_dir: Path,
    *,
    offline: bool,
    refresh: bool,
    remote_report: list[dict],
    local_report: list[dict],
    local_evidence_report: list[dict],
) -> Image.Image:
    kind = entry.get("kind")
    if kind == "svg_crop":
        return render_svg_crop(entry, cache_dir, local_evidence_report)
    if kind == "palette_diagram":
        return palette_diagram(entry)
    if kind == "rounded_primitive_diagram":
        return rounded_primitive_diagram()
    if kind == "icon_composer_renditions":
        return render_icon_composer_renditions(entry, cache_dir, local_evidence_report)
    if kind == "apple_guidance_diagram":
        return apple_guidance_diagram()
    if entry.get("local_app"):
        return render_app_icon(entry, cache_dir, refresh, local_report)
    if entry.get("asset_url"):
        path = resolve_remote_asset(
            entry,
            cache_dir / "remote",
            offline=offline,
            refresh=refresh,
            report=remote_report,
        )
        return apply_asset_crop(entry, open_rgba(path))
    if entry.get("local_asset"):
        return apply_asset_crop(entry, open_rgba(ensure_local_asset(entry["local_asset"])))
    raise ValueError(f"No render source for {entry.get('id', entry.get('title'))}")


def wrap_lines(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.ImageFont, width: int) -> list[str]:
    words = text.split()
    lines: list[str] = []
    current = ""
    for word in words:
        candidate = f"{current} {word}".strip()
        if current and draw.textlength(candidate, font=font) > width:
            lines.append(current)
            current = word
        else:
            current = candidate
    if current:
        lines.append(current)
    return lines


def draw_wrapped(
    draw: ImageDraw.ImageDraw,
    text: str,
    xy: tuple[int, int],
    width: int,
    font: ImageFont.ImageFont,
    fill: str,
    *,
    max_lines: int,
    line_height: int,
) -> int:
    lines = wrap_lines(draw, text, font, width)
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        last = lines[-1]
        while last and draw.textlength(last + "…", font=font) > width:
            last = last.rsplit(" ", 1)[0] if " " in last else last[:-1]
        lines[-1] = last.rstrip(" .") + "…"
    x, y = xy
    for line in lines:
        draw.text((x, y), line, font=font, fill=fill)
        y += line_height
    return y


def draw_pill(
    draw: ImageDraw.ImageDraw,
    xy: tuple[int, int],
    text: str,
    *,
    background: str,
    foreground: str,
    font: ImageFont.ImageFont,
    padding_x: int = 14,
    height: int = 34,
) -> tuple[int, int, int, int]:
    x, y = xy
    width = int(draw.textlength(text, font=font)) + padding_x * 2
    box = (x, y, x + width, y + height)
    draw.rounded_rectangle(box, radius=height // 2, fill=background)
    text_box = draw.textbbox((0, 0), text, font=font)
    text_height = text_box[3] - text_box[1]
    draw.text(
        (x + padding_x, y + (height - text_height) / 2 - text_box[1]),
        text,
        font=font,
        fill=foreground,
    )
    return box


def draw_header(
    canvas: Image.Image,
    *,
    title: str,
    subtitle: str,
    marker: str,
) -> None:
    draw = ImageDraw.Draw(canvas)
    draw.text((64, 40), "ROUND 1  ·  REFERENCE RESET", font=sf_font(21, "Semibold"), fill=SECONDARY)
    draw.text((64, 78), title, font=sf_font(56, "Bold"), fill=INK)
    draw.text((64, 148), subtitle, font=sf_font(27, "Regular"), fill=SECONDARY)
    marker_font = sf_font(20, "Semibold")
    marker_width = int(draw.textlength(marker, font=marker_font)) + 34
    draw_pill(
        draw,
        (canvas.width - 64 - marker_width, 50),
        marker,
        background="#DBD9D3",
        foreground=INK,
        font=marker_font,
        padding_x=17,
        height=40,
    )


def draw_footer(canvas: Image.Image, text: str) -> None:
    draw = ImageDraw.Draw(canvas)
    draw.text((64, canvas.height - 48), text, font=sf_font(20, "Medium"), fill=MUTED)


def render_physical_board(entries: list[dict], images: dict[str, Image.Image]) -> Image.Image:
    canvas = Image.new("RGBA", (2400, 1980), BOARD_BG)
    draw_header(
        canvas,
        title="Physical object evidence",
        subtitle="One construction property to study · one visual treatment not to copy",
        marker="ATTRIBUTABLE · NON-AI SOURCES",
    )
    draw = ImageDraw.Draw(canvas)
    margin, gap, top = 64, 24, 220
    card_width, card_height = 550, 530
    id_font = sf_font(20, "Semibold")
    title_font = sf_font(30, "Semibold")
    institution_font = sf_font(20, "Medium")
    label_font = sf_font(17, "Semibold")
    body_font = sf_font(21, "Regular")
    pill_font = sf_font(17, "Semibold")

    for index, entry in enumerate(entries):
        column, row = index % 4, index // 4
        x = margin + column * (card_width + gap)
        y = top + row * (card_height + gap)
        draw.rounded_rectangle(
            (x, y, x + card_width, y + card_height),
            radius=28,
            fill=CARD_BG,
            outline=HAIRLINE,
            width=2,
        )
        image_box = (x + 14, y + 14, x + card_width - 14, y + 222)
        paste_rounded(canvas, images[entry["id"]], image_box, 17)
        draw_pill(
            draw,
            (x + 28, y + 26),
            entry["family"].upper(),
            background="#E1DFDA",
            foreground=INK,
            font=pill_font,
            padding_x=12,
            height=32,
        )
        draw.text((x + 24, y + 241), entry["id"], font=id_font, fill=SECONDARY)
        draw.text((x + 24, y + 270), entry["title"], font=title_font, fill=INK)
        draw.text((x + 24, y + 308), entry["institution"], font=institution_font, fill=MUTED)
        draw.text((x + 24, y + 346), "STUDY", font=label_font, fill=SECONDARY)
        draw_wrapped(
            draw,
            entry["study"],
            (x + 24, y + 370),
            card_width - 48,
            body_font,
            INK,
            max_lines=3,
            line_height=25,
        )
        draw.text((x + 24, y + 452), "DO NOT COPY", font=label_font, fill=CAUTION)
        draw_wrapped(
            draw,
            entry["avoid"],
            (x + 24, y + 476),
            card_width - 48,
            body_font,
            SECONDARY,
            max_lines=2,
            line_height=25,
        )

    draw_footer(
        canvas,
        "Construction evidence, not palette authority · full provenance and hashes in reference-sources.json",
    )
    return canvas


def render_apple_board(
    entries: list[dict],
    images: dict[str, Image.Image],
    controls: list[dict],
    control_images: dict[str, Image.Image],
) -> Image.Image:
    canvas = Image.new("RGBA", (2400, 2600), BOARD_BG)
    draw_header(
        canvas,
        title="Apple construction and craft evidence",
        subtitle="Pinned local macOS 26 geometry · official current-generation and OS 27 evidence",
        marker="STUDY CRAFT · NEVER COPY SUBJECT",
    )
    draw = ImageDraw.Draw(canvas)
    margin, gap, top = 64, 24, 220
    card_width, card_height = 741, 500
    id_font = sf_font(20, "Semibold")
    title_font = sf_font(31, "Semibold")
    label_font = sf_font(17, "Semibold")
    body_font = sf_font(21, "Regular")
    role_font = sf_font(17, "Semibold")

    for index, entry in enumerate(entries):
        column, row = index % 3, index // 3
        x = margin + column * (card_width + gap)
        y = top + row * (card_height + gap)
        official = entry["source_tier"].startswith("official")
        border = OFFICIAL if official else LOCAL
        border_width = 4 if official else 2
        draw.rounded_rectangle(
            (x, y, x + card_width, y + card_height),
            radius=30,
            fill=CARD_BG,
            outline=border,
            width=border_width,
        )
        image_box = (x + 14, y + 14, x + card_width - 14, y + 215)
        paste_rounded(canvas, images[entry["id"]], image_box, 18)
        role_background = "#D8D6D0" if official else "#E6E4DF"
        draw_pill(
            draw,
            (x + 28, y + 26),
            entry["source_role"].upper(),
            background=role_background,
            foreground=INK,
            font=role_font,
            padding_x=12,
            height=32,
        )
        draw.text((x + 24, y + 235), entry["id"], font=id_font, fill=SECONDARY)
        draw.text((x + 24, y + 265), entry["title"], font=title_font, fill=INK)
        draw.text((x + 24, y + 313), "STUDY", font=label_font, fill=SECONDARY)
        draw_wrapped(
            draw,
            entry["study"],
            (x + 24, y + 337),
            card_width - 48,
            body_font,
            INK,
            max_lines=2,
            line_height=26,
        )
        draw.text((x + 24, y + 407), "DO NOT COPY", font=label_font, fill=CAUTION)
        draw_wrapped(
            draw,
            entry["avoid"],
            (x + 24, y + 431),
            card_width - 48,
            body_font,
            SECONDARY,
            max_lines=2,
            line_height=26,
        )

    collision_y = 2320
    draw.rounded_rectangle(
        (64, collision_y, 2336, collision_y + 170),
        radius=28,
        fill="#DEDDD8",
        outline=HAIRLINE,
        width=2,
    )
    draw.text((90, collision_y + 24), "COLLISION CONTROLS", font=sf_font(20, "Semibold"), fill=SECONDARY)
    draw.text(
        (90, collision_y + 59),
        "Glean must remain distinct from book, note, journal, canvas, file-browser, and writing-tool metaphors.",
        font=sf_font(22, "Medium"),
        fill=INK,
    )
    start_x = 1375
    for index, control in enumerate(controls):
        image = ImageOps.contain(control_images[control["title"]], (82, 82), Image.Resampling.LANCZOS)
        x = start_x + index * 150
        canvas.alpha_composite(image, (x, collision_y + 20 + (82 - image.height) // 2))
        draw.text((x - 2, collision_y + 112), control["title"], font=sf_font(19, "Medium"), fill=SECONDARY)

    draw_footer(
        canvas,
        "Dark border = official 2026 / OS 27 evidence · light gray border = pinned local macOS 26 geometry evidence",
    )
    return canvas


def render_anti_board(entries: list[dict], images: dict[str, Image.Image]) -> Image.Image:
    canvas = Image.new("RGBA", (2400, 1980), BOARD_BG)
    draw_header(
        canvas,
        title="Anti-references and explicit exclusions",
        subtitle="Rejected Glean readings and model-default treatments retained as constraints",
        marker="DO NOT REVIVE OR REMIX",
    )
    draw = ImageDraw.Draw(canvas)
    margin, gap, top = 64, 24, 220
    card_width, card_height = 550, 530
    id_font = sf_font(20, "Semibold")
    title_font = sf_font(29, "Semibold")
    label_font = sf_font(17, "Semibold")
    body_font = sf_font(21, "Regular")
    pill_font = sf_font(17, "Semibold")

    for index, entry in enumerate(entries):
        column, row = index % 4, index // 4
        x = margin + column * (card_width + gap)
        y = top + row * (card_height + gap)
        draw.rounded_rectangle(
            (x, y, x + card_width, y + card_height),
            radius=28,
            fill=CARD_BG,
            outline="#D9C2BE",
            width=2,
        )
        image_box = (x + 14, y + 14, x + card_width - 14, y + 222)
        image = images[entry["id"]]
        paste_rounded(canvas, image, image_box, 17)
        draw_pill(
            draw,
            (x + 28, y + 26),
            entry["misread"].upper(),
            background=CAUTION_BG,
            foreground=CAUTION,
            font=pill_font,
            padding_x=12,
            height=32,
        )

        if entry.get("kind") == "svg_crop":
            badge_size = 68
            badge_x = image_box[2] - badge_size - 14
            badge_y = image_box[3] - badge_size - 14
            draw.rounded_rectangle(
                (badge_x, badge_y, badge_x + badge_size, badge_y + badge_size),
                radius=14,
                fill="#F7F7F5",
                outline="#C5C3BE",
                width=2,
            )
            sample = ImageOps.contain(image, (32, 32), Image.Resampling.LANCZOS)
            canvas.alpha_composite(
                sample,
                (
                    badge_x + (badge_size - sample.width) // 2,
                    badge_y + (badge_size - sample.height) // 2,
                ),
            )

        draw.text((x + 24, y + 241), entry["id"], font=id_font, fill=SECONDARY)
        draw.text((x + 24, y + 270), entry["title"], font=title_font, fill=INK)
        draw.text((x + 24, y + 323), "WHY IT FAILS", font=label_font, fill=SECONDARY)
        draw_wrapped(
            draw,
            entry["why"],
            (x + 24, y + 347),
            card_width - 48,
            body_font,
            INK,
            max_lines=3,
            line_height=26,
        )
        draw.text((x + 24, y + 438), "DO NOT", font=label_font, fill=CAUTION)
        draw_wrapped(
            draw,
            entry["avoid"],
            (x + 24, y + 462),
            card_width - 48,
            body_font,
            SECONDARY,
            max_lines=2,
            line_height=26,
        )

    draw_footer(
        canvas,
        "32 px insets expose collapse where relevant · exclusions constrain later form, palette, and material gates",
    )
    return canvas


def save_board(image: Image.Image, path: Path) -> dict:
    image.convert("RGB").save(path, format="PNG", optimize=True, compress_level=9)
    with Image.open(path) as verification:
        if verification.size != image.size:
            raise ValueError(f"Unexpected board size for {path}: {verification.size}")
    return {
        "path": str(path.relative_to(REPO_ROOT)),
        "size": list(image.size),
        "sha256": sha256_path(path),
    }


def system_version() -> str:
    try:
        version = subprocess.check_output(["/usr/bin/sw_vers", "-productVersion"], text=True).strip()
        build = subprocess.check_output(["/usr/bin/sw_vers", "-buildVersion"], text=True).strip()
        return f"macOS {version} ({build})"
    except (OSError, subprocess.CalledProcessError):
        return platform.platform()


def main() -> int:
    args = parse_args()
    output_dir = args.output_dir.resolve()
    cache_dir = output_dir / "assets"
    output_dir.mkdir(parents=True, exist_ok=True)
    cache_dir.mkdir(parents=True, exist_ok=True)
    manifest = load_manifest()
    current_system = system_version()
    expected_system = manifest["local_apple_evidence_os"]
    if current_system != expected_system:
        raise ValueError(
            f"Local Apple evidence is pinned to {expected_system}, but this host is "
            f"{current_system}. Re-review and re-pin the rendered first-party icons."
        )
    remote_report: list[dict] = []
    local_report: list[dict] = []
    local_evidence_report: list[dict] = []

    physical_images = {
        entry["id"]: resolve_entry_image(
            entry,
            cache_dir,
            offline=args.offline,
            refresh=args.refresh,
            remote_report=remote_report,
            local_report=local_report,
            local_evidence_report=local_evidence_report,
        )
        for entry in manifest["physical_objects"]
    }
    apple_images = {
        entry["id"]: resolve_entry_image(
            entry,
            cache_dir,
            offline=args.offline,
            refresh=args.refresh,
            remote_report=remote_report,
            local_report=local_report,
            local_evidence_report=local_evidence_report,
        )
        for entry in manifest["apple_craft"]
    }
    anti_images = {
        entry["id"]: resolve_entry_image(
            entry,
            cache_dir,
            offline=args.offline,
            refresh=args.refresh,
            remote_report=remote_report,
            local_report=local_report,
            local_evidence_report=local_evidence_report,
        )
        for entry in manifest["anti_references"]
    }
    control_images = {
        entry["title"]: resolve_entry_image(
            entry,
            cache_dir,
            offline=args.offline,
            refresh=args.refresh,
            remote_report=remote_report,
            local_report=local_report,
            local_evidence_report=local_evidence_report,
        )
        for entry in manifest["apple_collision_controls"]
    }

    tool = locate_icon_composer_tool()
    report = {
        "renderer_version": 3,
        "renderer_sha256": sha256_path(Path(__file__).resolve()),
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "manifest": str(MANIFEST_PATH.relative_to(REPO_ROOT)),
        "manifest_sha256": sha256_path(MANIFEST_PATH),
        "system": current_system,
        "icon_composer_tool": str(tool),
        "icon_composer_tool_sha256": sha256_path(tool),
        "icon_composer_version": icon_composer_version(tool),
        "counts": {
            "official_apple_guidance": len(manifest["official_apple_guidance"]),
            "physical_objects": len(physical_images),
            "apple_craft": len(apple_images),
            "apple_collision_controls": len(control_images),
            "anti_references": len(anti_images),
        },
        "remote_assets": sorted(remote_report, key=lambda item: item["id"]),
        "local_app_icons": sorted(local_report, key=lambda item: item["id"]),
        "local_evidence": sorted(local_evidence_report, key=lambda item: item["id"]),
        "boards": [],
    }

    if args.verify_only:
        print(
            "Verified reference register: "
            f"{len(physical_images)} physical, {len(apple_images)} Apple, "
            f"{len(anti_images)} anti-reference entries."
        )
        return 0

    boards = [
        (
            "physical-object-evidence.png",
            render_physical_board(manifest["physical_objects"], physical_images),
        ),
        (
            "apple-craft-evidence.png",
            render_apple_board(
                manifest["apple_craft"],
                apple_images,
                manifest["apple_collision_controls"],
                control_images,
            ),
        ),
        (
            "anti-reference-evidence.png",
            render_anti_board(manifest["anti_references"], anti_images),
        ),
    ]
    for filename, board in boards:
        report["boards"].append(save_board(board, output_dir / filename))

    report_path = output_dir / "reference-source-report.json"
    report_path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"Wrote {len(boards)} reference boards to {output_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
