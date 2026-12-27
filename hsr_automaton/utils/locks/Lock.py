from automaton_commons.utils.locks.LockCore import LockCore, LockDef


# ==============================================
# Lock system
# ==============================================
class Lock(LockCore):
    DAILIES = "Dailies"
    ASSIGNMENTS = "Assignments"
    ECHO_OF_WAR = "EchoOfWar"
    ECHO_OF_WAR_MAX = 3
    COUPONS = "Coupons"
    # held while this week's coupons are being used up
    COUPONS_IN_USE = "CouponsInUse"

    DEFINITIONS = [
        LockDef(DAILIES),
        LockDef(ASSIGNMENTS),
        # no cooldown, so only the third attempt of the week locks it
        LockDef(ECHO_OF_WAR, LockDef.COOLDOWN, {"hours": 0, "quota": ECHO_OF_WAR_MAX, "quotaPeriod": LockDef.WEEKLY}),
        LockDef(COUPONS, LockDef.WEEKLY),
        LockDef(COUPONS_IN_USE, LockDef.WEEKLY, {"internal": True}),
    ]

    # What the clock says, also in a run that ignores the locks.
    @classmethod
    def IsHeld(cls, id_: str) -> bool:
        return any(state["held"] for state in cls.StateJson("") if (state["id"] == id_))
