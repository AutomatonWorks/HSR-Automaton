FUEL_POWER = 60
# where Trailblaze Power stops growing by itself; Fuel can push it past that
POWER_CAP = 300


class RefillBudget:
    """What a run may still refill, set by the stage picker's refill window. Stellar Jade is never part of it."""

    def __init__(self, reserved: int = 0, fuel: int = 0) -> None:
        self.reserved = max(0, int(reserved))
        self.fuel = max(0, int(fuel))

    def IsEmpty(self) -> bool:
        return (self.reserved == 0) and (self.fuel == 0)

    def Power(self) -> int:
        """The Trailblaze Power all of it gives."""
        return self.reserved + (self.fuel * FUEL_POWER)

    def Covers(self, reserved: int, fuel: int) -> bool:
        return (reserved <= self.reserved) and (fuel <= self.fuel)

    def Take(self, reserved: int, fuel: int) -> None:
        self.reserved -= reserved
        self.fuel -= fuel

    @staticmethod
    def GameTakes(missing: int, ownedReserved: int) -> tuple[int, int]:
        """(reserved, fuel) the game's quick refill takes for the missing power: Fuel only once the reserve is gone."""
        reserved = min(ownedReserved, missing)
        return reserved, -(-(missing - reserved) // FUEL_POWER)

    def __repr__(self) -> str:
        return f"RefillBudget(reserved={self.reserved}, fuel={self.fuel})"
