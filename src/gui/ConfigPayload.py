from automaton_commons.gui.ConfigPayloadCore import ConfigBlockCore, StageTablesJson
from automaton_commons.utils.ImageLoader import ImageLoader

# ConfigPayload: the shared config block for show_launch/show_macro.


def ConfigBlock() -> dict:
    from hsr_automaton.gui.StageSelectLogic import StageSelectHooks

    tables = StageTablesJson()
    placeholder = ""
    try:
        placeholder = ImageLoader.Get(StageSelectHooks.PlaceholderImage())
    except RuntimeError:
        pass

    extras = {
        "types": tables["types"],
        "stages": tables["stages"],
        "placeholder": placeholder,
    }
    return ConfigBlockCore("HSR-Automaton", extras)
