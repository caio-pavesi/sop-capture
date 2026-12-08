from overlay import edge_rects


def test_edge_rects_follow_the_monitor_position() -> None:
    # A monitor placed left of and above the primary one has negative coordinates
    assert edge_rects(-731, -1440, 3440, 1440, 4) == [
        (-731, -1440, 3440, 4),
        (-731, -4, 3440, 4),
        (-731, -1440, 4, 1440),
        (2705, -1440, 4, 1440),
    ]
