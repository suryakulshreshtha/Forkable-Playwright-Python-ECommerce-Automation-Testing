"""Visual comparison: does a screenshot still match its approved baseline?

Playwright's Python library can *take* screenshots, but (unlike the Node.js
test runner) it has no built-in screenshot assertion. This module is a small,
readable implementation built on Pillow, so you can see how the technique
works rather than treating it as magic. Module 19 walks through it.

The algorithm:

1. Open both images and check that they are the same size.
2. Compare them pixel by pixel. A pixel "differs" when any colour channel is
   further apart than ``channel_tolerance`` (anti-aliasing produces tiny,
   invisible differences that should not fail a test).
3. Fail when the share of differing pixels is above ``max_diff_ratio``.
4. On failure, save the actual image and a diff image next to each other so a
   person can see what changed.
"""

from __future__ import annotations

import io
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageChops


@dataclass(frozen=True)
class ImageComparison:
    same_size: bool
    differing_pixels: int
    total_pixels: int
    diff_image: Image.Image | None = None

    @property
    def diff_ratio(self) -> float:
        """Share of pixels that differ, from 0.0 (identical) to 1.0."""
        if not self.same_size:
            return 1.0
        return self.differing_pixels / self.total_pixels if self.total_pixels else 0.0


def _load(image: bytes | str | Path | Image.Image) -> Image.Image:
    if isinstance(image, Image.Image):
        return image.convert("RGB")
    if isinstance(image, bytes):
        return Image.open(io.BytesIO(image)).convert("RGB")
    return Image.open(image).convert("RGB")


def compare_images(
    expected: bytes | str | Path | Image.Image,
    actual: bytes | str | Path | Image.Image,
    channel_tolerance: int = 16,
) -> ImageComparison:
    """Compare two images and report how many pixels differ.

    ``channel_tolerance`` is on the 0-255 scale of one colour channel.
    """
    expected_image, actual_image = _load(expected), _load(actual)
    if expected_image.size != actual_image.size:
        return ImageComparison(same_size=False, differing_pixels=0, total_pixels=0)

    # difference() gives |expected - actual| per channel; a pixel counts as
    # different when its largest channel difference exceeds the tolerance.
    difference = ImageChops.difference(expected_image, actual_image)
    red, green, blue = difference.split()
    largest = ImageChops.lighter(ImageChops.lighter(red, green), blue)
    mask = largest.point(lambda value: 255 if value > channel_tolerance else 0)
    differing = mask.histogram()[255]

    # Paint the differing pixels red on a faded copy of the expected image.
    faded = Image.blend(expected_image, Image.new("RGB", expected_image.size, "white"), 0.7)
    highlight = Image.new("RGB", expected_image.size, (255, 0, 0))
    diff_image = Image.composite(highlight, faded, mask)

    width, height = expected_image.size
    return ImageComparison(
        same_size=True,
        differing_pixels=differing,
        total_pixels=width * height,
        diff_image=diff_image,
    )


class SnapshotMismatch(AssertionError):
    """The screenshot does not match its baseline."""


def assert_matches_baseline(
    actual_png: bytes,
    baseline: Path,
    *,
    update: bool = False,
    max_diff_ratio: float = 0.001,
    channel_tolerance: int = 16,
    failure_dir: Path | None = None,
) -> str:
    """Compare a screenshot with its baseline file.

    Returns ``"matched"``, ``"created"`` (no baseline existed, so this
    screenshot became the baseline) or ``"updated"`` (``update=True``).
    Raises :class:`SnapshotMismatch` when the images differ too much.
    """
    if update or not baseline.exists():
        existed = baseline.exists()
        baseline.parent.mkdir(parents=True, exist_ok=True)
        baseline.write_bytes(actual_png)
        return "updated" if existed else "created"

    result = compare_images(baseline, actual_png, channel_tolerance)
    if result.same_size and result.diff_ratio <= max_diff_ratio:
        return "matched"

    out = failure_dir or baseline.parent
    out.mkdir(parents=True, exist_ok=True)
    actual_path = out / f"{baseline.stem}-actual.png"
    actual_path.write_bytes(actual_png)
    details = "the image sizes differ"
    if result.diff_image is not None:
        diff_path = out / f"{baseline.stem}-diff.png"
        result.diff_image.save(diff_path)
        details = (
            f"{result.differing_pixels} of {result.total_pixels} pixels differ "
            f"({result.diff_ratio:.2%}, allowed {max_diff_ratio:.2%}); diff image: {diff_path}"
        )
    raise SnapshotMismatch(
        f"Screenshot does not match baseline {baseline.name}: {details}. "
        f"Actual image: {actual_path}. If the change is intended, rerun with --update-snapshots."
    )
