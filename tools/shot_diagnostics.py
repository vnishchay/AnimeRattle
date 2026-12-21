"""Advisory Pillow-only diagnostics for rendered proof frames."""

from PIL import ImageChops, ImageFilter, ImageStat

_CENTER_FRACTION = 0.5
_MIN_CENTER_WIDTH = 4
_MIN_CENTER_HEIGHT = 4
_LOW_CONTRAST_THRESHOLD = 0.004
_LOW_EDGE_THRESHOLD = 0.006
_CLIP_WARN_FRACTION = 0.30
_MOTION_WHOLE_MIN = 1.5
_MOTION_CENTER_MAX = 0.75
_MOTION_CENTER_RATIO_MAX = 0.25


def _central_box(width, height):
    center_width = max(1, int(width * _CENTER_FRACTION + 0.5))
    center_height = max(1, int(height * _CENTER_FRACTION + 0.5))
    left = (width - center_width) // 2
    top = (height - center_height) // 2
    return (left, top, left + center_width, top + center_height)


def _detail_metrics(gray, box):
    if gray.width < 2 or gray.height < 2:
        return 0.0, 0.0
    blurred = gray.filter(ImageFilter.GaussianBlur(radius=1.5))
    contrast_image = ImageChops.difference(gray, blurred).crop(box)
    contrast = ImageStat.Stat(contrast_image).mean[0] / 255.0
    dx = ImageChops.difference(gray, ImageChops.offset(gray, 1, 0))
    dy = ImageChops.difference(gray, ImageChops.offset(gray, 0, 1))
    edges = ImageChops.lighter(dx, dy).crop(box)
    edge_strength = ImageStat.Stat(edges).mean[0] / 255.0
    return contrast, edge_strength


def _clipping_metrics(gray):
    histogram = gray.histogram()
    total = gray.width * gray.height
    highlight = sum(histogram[250:]) / total
    shadow = sum(histogram[:6]) / total
    return highlight, shadow


def diagnose_shot(images):
    """Return JSON-safe advisory metrics and warnings for proof frames."""
    frames = list(images)
    if not frames:
        return {
            "metrics": {
                "frame_count": 0,
                "width": 0,
                "height": 0,
                "center_local_contrast": 0.0,
                "center_edge_strength": 0.0,
                "highlight_clip_fraction": 0.0,
                "shadow_clip_fraction": 0.0,
                "whole_motion": 0.0,
                "center_motion": 0.0,
                "center_motion_ratio": 0.0,
            },
            "warnings": [],
        }

    width, height = frames[0].size
    for index, image in enumerate(frames):
        if image.size != (width, height):
            raise ValueError(
                f"Proof frames must share one size; frame {index} is "
                f"{image.size}, expected {(width, height)}"
            )

    box = _central_box(width, height)
    center_width = box[2] - box[0]
    center_height = box[3] - box[1]
    contrast_total = 0.0
    edge_total = 0.0
    highlight_total = 0.0
    shadow_total = 0.0
    whole_motion_total = 0.0
    center_motion_total = 0.0
    motion_pairs = 0
    previous_gray = None

    for image in frames:
        rgb = image if image.mode == "RGB" else image.convert("RGB")
        gray = rgb.convert("L")
        contrast, edge_strength = _detail_metrics(gray, box)
        highlight, shadow = _clipping_metrics(gray)
        contrast_total += contrast
        edge_total += edge_strength
        highlight_total += highlight
        shadow_total += shadow

        if previous_gray is not None:
            diff = ImageChops.difference(previous_gray, gray)
            whole_motion_total += ImageStat.Stat(diff).mean[0]
            center_motion_total += ImageStat.Stat(diff.crop(box)).mean[0]
            motion_pairs += 1
        previous_gray = gray

    count = len(frames)
    center_contrast = contrast_total / count
    center_edge = edge_total / count
    highlight_fraction = highlight_total / count
    shadow_fraction = shadow_total / count
    whole_motion = whole_motion_total / motion_pairs if motion_pairs else 0.0
    center_motion = center_motion_total / motion_pairs if motion_pairs else 0.0
    center_motion_ratio = center_motion / whole_motion if whole_motion > 1e-9 else 0.0

    warnings = []
    if (
        center_width >= _MIN_CENTER_WIDTH
        and center_height >= _MIN_CENTER_HEIGHT
        and center_contrast < _LOW_CONTRAST_THRESHOLD
        and center_edge < _LOW_EDGE_THRESHOLD
    ):
        warnings.append(
            "Central subject detail/edge contrast is very low; check focus, "
            "softness, or subject visibility (advisory)."
        )
    if highlight_fraction > _CLIP_WARN_FRACTION:
        warnings.append(
            f"Highlight clipping covers {highlight_fraction:.0%} of proof-frame "
            "pixels; check exposure (advisory)."
        )
    if shadow_fraction > _CLIP_WARN_FRACTION:
        warnings.append(
            f"Shadow clipping covers {shadow_fraction:.0%} of proof-frame pixels; "
            "check exposure (advisory)."
        )
    if (
        motion_pairs
        and whole_motion >= _MOTION_WHOLE_MIN
        and center_motion <= _MOTION_CENTER_MAX
        and center_motion_ratio <= _MOTION_CENTER_RATIO_MAX
    ):
        warnings.append(
            "Background motion dominates while the central subject stays nearly "
            "frozen; verify subject animation is visible (advisory)."
        )

    return {
        "metrics": {
            "frame_count": count,
            "width": width,
            "height": height,
            "center_local_contrast": round(center_contrast, 6),
            "center_edge_strength": round(center_edge, 6),
            "highlight_clip_fraction": round(highlight_fraction, 6),
            "shadow_clip_fraction": round(shadow_fraction, 6),
            "whole_motion": round(whole_motion, 6),
            "center_motion": round(center_motion, 6),
            "center_motion_ratio": round(center_motion_ratio, 6),
        },
        "warnings": warnings,
    }
