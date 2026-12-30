from automaton_commons.utils.hotkeys.KeyCore import KeyCore

# Example
# GET -> Key.Bag -> returns "b"
# USE -> SendKey(Key.Bag)


class _KeyProperty:
    # AHK static `=>` property: read on every access through KeyCore.get (which caches the ini value)
    def __init__(self, iniKey, default):
        self._iniKey = iniKey
        self._default = default

    def __get__(self, instance, owner):
        return owner.Get(self._iniKey, self._default)


class Key(KeyCore):
    Phone = _KeyProperty("phone_key", "esc")
    Events = _KeyProperty("events_key", "F1")
    BattlePass = _KeyProperty("battlepass_key", "F2")
    Guide = _KeyProperty("interastral_peace_guide_key", "F4")
    Bag = _KeyProperty("bag_key", "b")
    MoveForward = _KeyProperty("move_forward_key", "w")
    Technique = _KeyProperty("technique_key", "e")
    BattleSpeed = _KeyProperty("battle_speed_key", "b")
    BattleAuto = _KeyProperty("battle_auto_key", "v")
