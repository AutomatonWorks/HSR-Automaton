from automaton_commons.gui.ConfigPayloadCore import ConfigBlockCore, StageTablesJson
from automaton_commons.utils.screen.ImageLoader import ImageLoader
from hsr_automaton.battle.TeamSetup import TeamSetup
from hsr_automaton.gui import GameConf
from hsr_automaton.utils.calendar.Bounty import Bounty
from hsr_automaton.utils.locks.Lock import Lock
from hsr_automaton.utils.power.CouponPlan import CouponPlan

# ConfigPayload: the shared config block for show_launch/show_macro.

# The numbers of the coupon rule, edited in the lock's menu
LOCK_LIMITS = {
    Lock.COUPONS: [
        {"key": CouponPlan.WEEK_START_KEY, "default": CouponPlan.WEEK_START, "max": CouponPlan.CAP,
         "not_below": CouponPlan.RESERVE_KEY},
        {"key": CouponPlan.RESERVE_KEY, "default": CouponPlan.RESERVE, "max": CouponPlan.CAP,
         "not_above": CouponPlan.WEEK_START_KEY},
    ],
}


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
        "lock_limits": LOCK_LIMITS,
    }
    return ConfigBlockCore("HSR-Automaton", extras)


# The account form with the choices the config block sends, for the settings the manager may change.
def AccountForm(strings: dict | None) -> list:
    return GameConf.AccountSchema([], GameConf.DAILIES_AREA_DEFAULT, strings=strings)
