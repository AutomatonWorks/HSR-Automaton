from automaton_commons.gui.ConfigPayloadCore import ConfigBlockCore, StageTablesJson
from automaton_commons.utils.ImageLoader import ImageLoader
from hsr_automaton.gui import GameConf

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


# The account form with the choices the config block sends, for the settings the manager may change.
def AccountForm(strings: dict | None) -> list:
    return GameConf.AccountSchema([], GameConf.DAILIES_AREA_DEFAULT, strings=strings)
