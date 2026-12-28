from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from automaton_commons.utils.login.AccountSettings import AccountSettings
from hsr_automaton.utils.locks.Lock import Lock

# =======================================
# What a run may spend of the Quick Farm coupons, like ZZZ's RefillPlan for the battery
# =======================================


class CouponPlan:
    # What the game holds at most
    CAP = 1000
    # Account settings and their defaults. Coupons that stay, unless the user switched Quick Farm on
    RESERVE_KEY = "CouponReserve"
    RESERVE = 700
    # A week starts using them only above this
    WEEK_START_KEY = "CouponWeekStart"
    WEEK_START = 900

    # choice: the picker's toggle, None when nobody was asked and the week's lock decides
    def __init__(self, choice=None) -> None:
        self.isWanted = (not Lock.IsLocked(Lock.COUPONS)) if (choice is None) else choice
        # The toggle starts off, so on is the user's choice: no rules then, and the lock stays as it is
        self.isManual = bool(choice)
        self.reserve = self._Read(self.RESERVE_KEY, self.RESERVE)
        self.weekStart = self._Read(self.WEEK_START_KEY, self.WEEK_START)

    # An invalid number is the default: as a 0 it would spend every coupon
    @classmethod
    def _Read(cls, key, default) -> int:
        text = str(AccountSettings.Read(key, default)).strip()
        return int(text) if (text.isdecimal() and (int(text) <= cls.CAP)) else default

    # The attempts these coupons may pay for. Locks the week once that is none.
    def Attempts(self, coupons, couponStep) -> int:
        if self.isManual:
            return coupons // couponStep
        # an excess below one attempt's coupons cannot be spent
        attempts = max(coupons - self.reserve, 0) // couponStep
        isInUse = Lock.IsHeld(Lock.COUPONS_IN_USE)
        if (attempts > 0) and (isInUse or (coupons > self.weekStart)):
            if not isInUse:
                Lock.UpdateLock(Lock.COUPONS_IN_USE)
            return attempts
        Logger.Log(f"{coupons} coupons, none to use until next week.", LogLevel.INFO)
        Lock.UpdateLock(Lock.COUPONS)
        if isInUse:
            Lock.ReleaseLock(Lock.COUPONS_IN_USE)
        return 0
