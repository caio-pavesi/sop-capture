from pathlib import Path

from PIL import Image as PILImage

from models import Image, Point
from screenshots import MssScreenshotter


class FakeSct:
    monitors = [
        {"left": 0, "top": 0, "width": 400, "height": 400},
        {"left": 100, "top": 50, "width": 200, "height": 100},
    ]


def make_screenshotter() -> MssScreenshotter:
    screenshotter = MssScreenshotter(1, marker_radius_px=10, marker_width_px=2)
    screenshotter._sct = lambda: FakeSct()  # type: ignore[method-assign]
    return screenshotter


def test_marker_is_a_red_unfilled_circle_at_the_monitor_relative_position(
    tmp_path: Path,
) -> None:
    # Absolute (200, 100) is (100, 50) on the 200x100 monitor starting at (100, 50)
    image = Image(200, 100, bytes([30, 60, 90]) * 200 * 100)
    path = tmp_path / "shot.png"

    make_screenshotter().save(image, path, Point(200, 100))

    with PILImage.open(path) as saved:
        assert saved.getpixel((110, 50)) == (255, 0, 0)  # on the circle's right edge
        assert saved.getpixel((100, 50)) == (30, 60, 90)  # centre stays untouched
        assert saved.getpixel((5, 5)) == (30, 60, 90)


def test_marker_scales_with_image_resolution(tmp_path: Path) -> None:
    # Image is twice the monitor's logical size (e.g. macOS Retina)
    image = Image(400, 200, bytes([30, 60, 90]) * 400 * 200)
    path = tmp_path / "shot.png"

    make_screenshotter().save(image, path, Point(200, 100))

    with PILImage.open(path) as saved:
        assert saved.getpixel((220, 100)) == (255, 0, 0)
        assert saved.getpixel((200, 100)) == (30, 60, 90)


def test_no_marker_leaves_image_untouched(tmp_path: Path) -> None:
    image = Image(200, 100, bytes([30, 60, 90]) * 200 * 100)
    path = tmp_path / "shot.png"

    make_screenshotter().save(image, path)

    with PILImage.open(path) as saved:
        assert saved.getcolors() == [(200 * 100, (30, 60, 90))]
