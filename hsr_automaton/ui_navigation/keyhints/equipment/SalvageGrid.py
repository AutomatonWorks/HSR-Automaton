from automaton_commons.screen.capture.LibScreen import GetAspectRatio, GetGameClientSize, IsUltrawide, Resolution
from automaton_commons.screen.navigation.ItemGrid import ItemGrid


# The relic list of Inventory > Salvage Relic. The same layout at every resolution, but
# the number of columns follows the screen width and the rows follow the options bar.
class SalvageGrid(ItemGrid):
    # 21:9 fits one more column at 1440 than at 1080.
    ULTRAWIDE_COLUMNS = {Resolution.FHD: 15, Resolution.QHD: 16}
    COLUMNS = 10
    ROWS = 4
    # "Salvage the 5-star Relic into" appears once relics are selected and covers the 4th row.
    ROWS_WITH_OPTIONS = 3
    # 16:10 is tall enough to keep it.
    ROWS_WITH_OPTIONS_16_10 = 4

    # lastTile is the last column of the 4th row; columns and rows come from Layout().
    # cardMarker is the relic card, empty while nothing is selected.
    def __init__(self, name: str, marker, firstTile, lastTile, optionsMarker, cardMarker, hint: dict,
                 wheelNotches: int) -> None:
        super().__init__(name, marker, firstTile, lastTile, 0, 0, hint, wheelNotches)
        self.optionsMarker = optionsMarker
        self.cardMarker = cardMarker

    # With nothing selected there is no tile to move from, so start at the first one.
    def Step(self, dx: int, dy: int) -> None:
        if not self.cardMarker.IsOnScreen():
            first = self.firstTile.GetCoords()
            self._Select(first[0], first[1])
            return
        super().Step(dx, dy)

    def Layout(self) -> dict:
        first = self.firstTile.GetCoords()
        full = self.lastTile.GetCoords()
        columns = SalvageGrid.ULTRAWIDE_COLUMNS[GetGameClientSize()[1]] if IsUltrawide() else SalvageGrid.COLUMNS
        rowsWithOptions = SalvageGrid.ROWS_WITH_OPTIONS_16_10 if (GetAspectRatio() == "16:10") else SalvageGrid.ROWS_WITH_OPTIONS
        rows = rowsWithOptions if self.optionsMarker.IsOnScreen() else SalvageGrid.ROWS
        pitchY = (full[1] - first[1]) / (SalvageGrid.ROWS - 1)
        return {"first": first, "last": [full[0], first[1] + (pitchY * (rows - 1))], "columns": columns, "rows": rows}
