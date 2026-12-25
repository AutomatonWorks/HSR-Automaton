from automaton_commons.utils.locks.LockCore import LockCore, LockDef


# ==============================================
# Lock system
# ==============================================
class Lock(LockCore):
    DAILIES = "Dailies"
    ASSIGNMENTS = "Assignments"
    ECHO_OF_WAR = "EchoOfWar"
    COUPONS = "Coupons"
    # held while this week's coupons are being used up
    COUPONS_IN_USE = "CouponsInUse"

    DEFINITIONS = [
        LockDef(DAILIES),
        LockDef(ASSIGNMENTS),
        LockDef(ECHO_OF_WAR, LockDef.WEEKLY),
        LockDef(COUPONS, LockDef.WEEKLY),
        LockDef(COUPONS_IN_USE, LockDef.WEEKLY, {"internal": True}),
    ]

    # What the clock says, also in a run that ignores the locks.
    @classmethod
    def IsHeld(cls, id_: str) -> bool:
        return any(state["held"] for state in cls.StateJson("") if (state["id"] == id_))
