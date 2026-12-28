from automaton_commons.gui.ConfigPayloadCore import ConfigBlockCore, StageTablesJson
from automaton_commons.utils.screen.ImageLoader import ImageLoader
from hsr_automaton.battle.TeamSetup import TeamSetup
from hsr_automaton.gui import GameConf
from hsr_automaton.utils.calendar.Bounty import Bounty

# ConfigPayload: the shared config block for show_launch/show_macro.


def ConfigBlock() -> dict:
    from hsr_automaton.gui.StageSelectLogic import StageSelectHooks

    tables = StageTablesJson()
    placeholder = ""
    try:
        placeholder = ImageLoader.Get(StageSelectHooks.PlaceholderImage())
    except RuntimeError:
        pass
    activeBounties = Bounty.ActiveMultipliers()

    extras = {
        "types": tables["types"],
        "stages": tables["stages"],
        "badges": Bounty.BadgesJson(activeBounties),
        "preset_badge": Bounty.Badge(Bounty.MaxMultiplier(activeBounties)),
        "placeholder": placeholder,
        "team_number_key": TeamSetup.KEY,
    }
    return ConfigBlockCore("HSR-Automaton", extras)


# The account form with the choices the config block sends, for the settings the manager may change.
def AccountForm(strings: dict | None) -> list:
    return GameConf.AccountSchema([], GameConf.DAILIES_AREA_DEFAULT, strings=strings)
