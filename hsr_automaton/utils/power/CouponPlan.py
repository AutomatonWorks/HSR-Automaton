from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from hsr_automaton.utils.locks.Lock import Lock

# =======================================
# What a run may spend of the Quick Farm coupons, like ZZZ's RefillPlan for the battery
# =======================================


class CouponPlan:
    # Coupons that stay, unless the user switched Quick Farm on
    RESERVE = 700
    # A week starts using them only above this
    WEEK_START = 900

    # choice: the picker's toggle, None when nobody was asked and the week's lock decides
    def __init__(self, choice=None) -> None:
        isWeekLocked = Lock.IsLocked(Lock.COUPONS)
        self.isWanted = (not isWeekLocked) if (choice is None) else choice
        # Only a locked week tells a choice from the toggle's own start: no rules then, and the lock stays as it is
        self.isManual = bool(choice) and isWeekLocked

    # The attempts these coupons may pay for. Locks the week once that is none.
    def Attempts(self, coupons, couponStep) -> int:
        if self.isManual:
            return coupons // couponStep
        # an excess below one attempt's coupons cannot be spent
        attempts = max(coupons - self.RESERVE, 0) // couponStep
        isInUse = Lock.IsHeld(Lock.COUPONS_IN_USE)
        if (attempts > 0) and (isInUse or (coupons > self.WEEK_START)):
            if not isInUse:
                Lock.UpdateLock(Lock.COUPONS_IN_USE)
            return attempts
        Logger.Log(f"{coupons} coupons, none to use until next week.", LogLevel.INFO)
        Lock.UpdateLock(Lock.COUPONS)
        if isInUse:
            Lock.ReleaseLock(Lock.COUPONS_IN_USE)
        return 0
