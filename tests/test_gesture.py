from gesture import Click, Drag, GestureDetector
from models import Point


def test_release_near_press_is_click() -> None:
    gestures = GestureDetector(drag_threshold_px=5)
    gestures.on_press("left", Point(10, 10))
    gestures.on_move(Point(12, 11))

    assert gestures.on_release("left", Point(12, 11)) == Click("left", Point(10, 10))


def test_moving_past_threshold_is_drag_even_if_released_at_origin() -> None:
    gestures = GestureDetector(drag_threshold_px=5)
    gestures.on_press("left", Point(10, 10))
    gestures.on_move(Point(50, 10))

    assert gestures.is_dragging("left")
    assert gestures.on_release("left", Point(10, 10)) == Drag(
        "left", Point(10, 10), Point(10, 10)
    )


def test_release_without_press_is_ignored() -> None:
    assert GestureDetector(5).on_release("left", Point(0, 0)) is None


def test_interrupt_returns_only_started_drags() -> None:
    gestures = GestureDetector(drag_threshold_px=5)
    gestures.on_press("left", Point(0, 0))
    gestures.on_press("right", Point(100, 100))
    gestures.on_move(
        Point(40, 0)
    )  # both are now beyond the threshold from their origin

    drags = gestures.interrupt()

    assert {drag.button for drag in drags} == {"left", "right"}
    assert all(drag.end is None for drag in drags)
    assert gestures.interrupt() == []
