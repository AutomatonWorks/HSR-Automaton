"""The team setup: the account's team is found by the number the game shows, whatever its place."""

import numpy as np
import pytest

from automaton_commons.utils.login.AccountSettings import AccountSettings
from automaton_commons.utils.macros.DryRun import DryRun
from hsr_automaton.battle import Battle as BattleModule
from hsr_automaton.battle import TeamSetup as TeamSetupModule
from hsr_automaton.battle.Battle import Battle
from hsr_automaton.battle.TeamSetup import TeamSetup
from hsr_automaton.screen.Offset import Offset

# starred teams stand first
ORDER = [2, 5, 6, 8, 1, 3, 4, 7, 9, 10, 11, 12]


class _Teams:
    """The game's teams: the arrow selects the next one and starts over after the last."""

    def __init__(self, order, selected):
        self.order = order
        self.selected = selected
        self.clicks = 0
        self.lostClicks = 0
        self.ms = 0
        self.isReadable = True

    def Click(self, _button):
        self.clicks += 1
        if self.lostClicks > 0:
            self.lostClicks -= 1
            return
        self.selected = self.order[(self.order.index(self.selected) + 1) % len(self.order)]

    def Sleep(self, ms):
        self.ms += ms


@pytest.fixture
def teams(host, monkeypatch):
    fake = _Teams(ORDER, 1)
    monkeypatch.setattr(TeamSetupModule, "Click", fake.Click)
    monkeypatch.setattr(TeamSetupModule, "Sleep", fake.Sleep)
    monkeypatch.setattr(TeamSetupModule, "TickCount", lambda: fake.ms)
    monkeypatch.setattr(TeamSetupModule, "KeepPicture", lambda name: "picture.png")
    monkeypatch.setattr(TeamSetupModule.StatusOverlay, "Step", lambda *args: None)
    monkeypatch.setattr(TeamSetup, "ReadTeam", classmethod(lambda cls: fake.selected if fake.isReadable else None))
    return fake


def _Set(team):
    AccountSettings.Write(team, TeamSetup.KEY)


def test_WithoutATeamTheGamesOwnIsKept(teams):
    teams.isReadable = False
    TeamSetup.Select()
    assert (teams.selected, teams.clicks) == (1, 0)


@pytest.mark.parametrize(("saved", "wanted"), [(12, 12), (13, 0)])
def test_TheGameHasTwelveTeams(teams, saved, wanted):
    _Set(saved)
    assert TeamSetup.WantedTeam() == wanted


def test_TheSelectedTeamIsLeftAlone(teams):
    _Set(1)
    TeamSetup.Select()
    assert teams.clicks == 0


@pytest.mark.parametrize(("wanted", "clicks"), [(3, 1), (12, 7), (2, 8), (8, 11)])
def test_TheTeamIsFoundByItsNumber(teams, wanted, clicks):
    _Set(wanted)
    TeamSetup.Select()
    assert (teams.selected, teams.clicks) == (wanted, clicks)


def test_ALostClickIsRepeated(teams):
    _Set(3)
    teams.lostClicks = 1
    TeamSetup.Select()
    assert (teams.selected, teams.clicks) == (3, 2)


def test_AnArrowWithoutEffectStops(teams):
    _Set(3)
    teams.lostClicks = 100
    with pytest.raises(RuntimeError, match="could not be read, see picture.png"):
        TeamSetup.Select()
    assert teams.clicks == TeamSetup.STEP_CLICKS


def test_AMissingTeamStopsOnTheTeamItStartedWith(teams):
    teams.order = [team for team in ORDER if team != 12]
    _Set(12)
    with pytest.raises(RuntimeError, match="Team 12 does not exist"):
        TeamSetup.Select()
    assert (teams.selected, teams.clicks) == (1, len(teams.order))


def test_AnUnreadTeamStops(teams):
    _Set(3)
    teams.isReadable = False
    with pytest.raises(RuntimeError, match="could not be read, see picture.png"):
        TeamSetup.Select()
    assert teams.clicks == 0


# Sparks of the background crossed the number in every other frame
def test_UnreadFramesBetweenTwoEqualReadsDoNotCount(teams, monkeypatch):
    _Set(8)
    reads = iter([6, 6, 6, 8, None, 8])
    monkeypatch.setattr(TeamSetup, "ReadTeam", classmethod(lambda cls: next(reads)))
    TeamSetup.Select()
    assert teams.clicks == 1


def test_TwoDifferentReadsAreNotTrusted(teams, monkeypatch):
    _Set(8)
    reads = iter([6, None, 8, None, 6, 8, 8])
    monkeypatch.setattr(TeamSetup, "ReadTeam", classmethod(lambda cls: next(reads)))
    TeamSetup.Select()
    assert (teams.clicks, next(reads, "all read")) == (0, "all read")


def test_AWrongTeamStartsNoFight(teams, monkeypatch):
    clicks = []
    monkeypatch.setattr(BattleModule, "Click", clicks.append)
    monkeypatch.setattr(BattleModule.BattleScreen, "MouseAway", classmethod(lambda cls: None))
    monkeypatch.setattr(BattleModule.BattleScreen, "Press", classmethod(lambda cls, button: clicks.append(button)))
    monkeypatch.setattr(BattleModule, "Sleep", lambda ms: None)
    monkeypatch.setattr(BattleModule.StatusOverlay, "Step", lambda *args: None)
    monkeypatch.setattr(Battle, "_WaitForTeamSetup", classmethod(lambda cls: True))
    monkeypatch.setattr(DryRun, "active", False)
    teams.order = [team for team in ORDER if team != 12]
    _Set(12)
    with pytest.raises(RuntimeError, match="Team 12 does not exist"):
        Battle.Start()
    assert clicks == [Battle.CHALLENGE_BTN]


# =======================================
# Reading the number
# =======================================


# Strokes of each digit in a box of 1 x 1
STROKES = {
    "0": [[(0.25, 0), (0.75, 0), (1, 0.15), (1, 0.85), (0.75, 1), (0.25, 1), (0, 0.85), (0, 0.15), (0.25, 0)]],
    "1": [[(0.1, 0.2), (0.5, 0), (0.5, 1)]],
    "2": [[(0, 0.2), (0.2, 0), (0.8, 0), (1, 0.2), (1, 0.4), (0, 1), (1, 1)]],
    "4": [[(0.7, 1), (0.7, 0), (0, 0.7), (1, 0.7)]],
    "8": [[(0.25, 0), (0.75, 0), (0.95, 0.12), (0.95, 0.35), (0.7, 0.47), (0.3, 0.47), (0.05, 0.35), (0.05, 0.12), (0.25, 0)],
          [(0.3, 0.47), (0.7, 0.47), (1, 0.6), (1, 0.88), (0.75, 1), (0.25, 1), (0, 0.88), (0, 0.6), (0.3, 0.47)]],
}


def _DrawNumber(painter, number, x, y, height):
    from PySide6.QtCore import QPointF
    from PySide6.QtGui import QPolygonF

    width = height * 0.45
    for index, digit in enumerate(number):
        left = x + (index * height * 0.78)
        for stroke in STROKES[digit]:
            painter.drawPolyline(QPolygonF([QPointF(left + (px * width), y + (py * height)) for px, py in stroke]))


@pytest.fixture(params=[(1920, 1080), (3440, 1440)], ids=["FHD", "QHD"])
def tab(request, gameScreen):
    """Draws the selected number at a place in the row, a gold star that touches it and a star of the sky above it."""
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QColor, QImage, QPainter, QPen

    width, height = request.param

    def Draw(number, place=2, underline=1.0):
        gameScreen(np.zeros((height, width, 4), np.uint8))
        tabWidth = Offset.TEAM_TAB.Get()
        tabs = TeamSetup.TABS_AREA.Require()
        left = tabs.GetTopLeftCoords()[0] + 10 + (place * tabWidth)
        top = tabs.GetTopLeftCoords()[1]
        digitHeight = tabWidth * 0.25
        image = QImage(width, height, QImage.Format.Format_RGB32)
        image.fill(QColor(20, 18, 48))
        painter = QPainter(image)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.fillRect(left + int(tabWidth * 0.68), top + int(tabWidth * 0.12), tabWidth // 7, tabWidth // 7,
                         QColor(255, 168, 32))
        painter.fillRect(left + int(tabWidth * 0.32), top + 1, 2, 2, QColor(255, 255, 255))
        painter.setPen(QPen(QColor(255, 229, 175), tabWidth * 0.035, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        _DrawNumber(painter, number, left + (tabWidth * 0.32), top + (tabWidth * 0.08), digitHeight)
        painter.fillRect(left, TeamSetup.UNDERLINE_AREA.Require().GetTopLeftCoords()[1] + 4, int(tabWidth * underline), 4,
                         QColor(255, 255, 255))
        painter.end()
        gameScreen(np.frombuffer(image.constBits(), np.uint8).reshape(height, width, 4).copy())

    return Draw


@pytest.mark.parametrize("number", ["01", "04", "08", "10", "11", "12"])
def test_TheSelectedNumberIsRead(tab, number):
    tab(number)
    assert TeamSetup.ReadTeam() == int(number)


def test_LooseSparksAreCutOffADigit():
    digit = np.zeros((20, 12), bool)
    digit[2:18, 2:4] = digit[2:18, 7:9] = digit[2:4, 2:9] = True
    withSparks = digit.copy()
    withSparks[8:10, 5] = withSparks[15:19, 11] = withSparks[0, 0] = True
    assert (TeamSetup._LargestShape(withSparks) == digit).all()


def test_AFadedUnderlineAtTheEndOfTheRowCounts(tab):
    tab("11", 10, 0.85)
    assert TeamSetup.ReadTeam() == 11


def test_WithoutAnUnderlineNoTeamIsRead(tab):
    tab("01", 2, 0.3)
    assert TeamSetup.ReadTeam() is None
