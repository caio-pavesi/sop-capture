from pynput import keyboard

from input_listeners import describe_key


def test_describe_key() -> None:
    assert describe_key(keyboard.Key.enter) == ("enter", None)
    assert describe_key(keyboard.KeyCode.from_char("H")) == ("h", "H")
    # On Windows ctrl+c reports a control character; fall back to the virtual key
    assert describe_key(keyboard.KeyCode.from_vk(0x43)) == ("c", None)
    assert describe_key(keyboard.KeyCode(vk=0x6B, char="\x03")) == ("vk_107", None)
