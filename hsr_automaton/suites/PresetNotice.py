"""PresetNotice: the card shown while the game starts for a preset run."""

from automaton_commons.gui.ConfigPayloadCore import StageIcon
from automaton_commons.gui.overlay.NoticeCard import NoticeCard, NoticeInfo
from automaton_commons.gui.overlay.OverlayNotice import OverlayNotice
from automaton_commons.i18n.Locale import Locale
from automaton_commons.remote.RemoteRuns import RemoteRuns
from automaton_commons.utils.calendar.Reminder import Reminder
from automaton_commons.utils.login.AccountSettings import AccountSettings
from hsr_automaton.types.StageDatabase import StageDatabase
from hsr_automaton.types.StageTypeDatabase import StageTypeDatabase
from hsr_automaton.ui_navigation.Game import Game
from hsr_automaton.utils.calendar.Bounty import Bounty

END_SCREENS = ("bag", "events")


class PresetNotice:

    @classmethod
    def Show(cls, typeID: int, stageID: int, withEndScreen: bool) -> None:
        stageDB = StageDatabase.GetInstance()
        infos = [NoticeInfo(Locale.Get("notice_card.account"), AccountSettings.DisplayName(AccountSettings.GetActive()))]
        if withEndScreen and (not RemoteRuns.IsFollowed()):
            infos.append(NoticeInfo(Locale.Get("gui.account_settings.end_screen.label"), Locale.Get(
                "gui.account_settings.end_screen.option_" + END_SCREENS[Game.EndScreenChoice()])))
        OverlayNotice.ShowCard(NoticeCard(
            title=Locale.Get("notice_card.title"),
            name=stageDB.GetNameByID(typeID, stageID),
            typeName=StageTypeDatabase.GetInstance().GetById(typeID).name,
            badge=Bounty.Badge(Bounty.TypeMultiplier(Bounty.ActiveMultipliers(), typeID)),
            image=StageIcon(stageDB.GetImageByIDs(typeID, stageID)),
            portraits=(),
            infos=tuple(infos),
            events=Reminder.CardEvents(),
        ))
