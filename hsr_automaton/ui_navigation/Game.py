from automaton_commons.LibCommon import Click, FindExclamation, SendKey
from automaton_commons.screen.capture.LibScreen import AspectRatio, Position, Resolution
from automaton_commons.screen.navigation.ScreenNav import BackToScreen, IsInScreen, OpenByKey
from automaton_commons.types.PixelDef import PixelDef
from automaton_commons.utils.config.IniValidator import IniValidator
from automaton_commons.utils.diagnostics.Logger import Logger, LogLevel
from automaton_commons.utils.launch.GameCore import GameCore
from automaton_commons.utils.login.AccountSettings import AccountSettings
from hsr_automaton.screen.Offset import Offset
from hsr_automaton.utils.hotkeys.Key import Key
from hsr_automaton.utils.reporting.Report import GlobalReport

# ================================================
# Functions that happen while you are "In Game"
# or want to return to it.
#
# "In Game" means where you can move the character.
# ================================================


class Game(GameCore):
    REPORT = GlobalReport

    REWARDS_SCREEN = PixelDef("0xCBB584", Position.C, AspectRatio.U, "Game.REWARDS_SCREEN", {
        Resolution.FHD: [1280, 106, Offset.NONE],
        Resolution.QHD: [1720, 141, Offset.NONE]
    })

    class UI:
        CHARA_ICON = PixelDef("0xE5E5E5", Position.R, AspectRatio.U, "UI.CHARA_ICON", {
            Resolution.FHD: [2485, 54, Offset.NONE],
            Resolution.QHD: [3340, 72, Offset.NONE]
        })
        EVENTS_ICON = PixelDef("0xF7F7F7", Position.R, AspectRatio.U, "UI.EVENTS_ICON", {
            Resolution.FHD: [2055, 68, Offset.NONE],
            Resolution.QHD: [2767, 90, Offset.NONE]
        })

        PHONE_EX = PixelDef("", Position.L, AspectRatio.U, "UI.PHONE_EX", {
            Resolution.FHD: [60, 48, Offset.NONE],
            Resolution.QHD: [80, 64, Offset.NONE]
        })
        BP_EX = PixelDef("", Position.R, AspectRatio.U, "UI.BP_EX", {
            Resolution.FHD: [2096, 23, Offset.NONE],
            Resolution.QHD: [2821, 31, Offset.NONE]
        })
        GUIDE_EX = PixelDef("", Position.R, AspectRatio.U, "UI.Guide_EX", {
            Resolution.FHD: [2262, 23, Offset.NONE],
            Resolution.QHD: [3042, 31, Offset.NONE]
        })

    class Phone:
        THREE_POINTS_ICON = PixelDef("0xF6F6F6", Position.R, AspectRatio.U, "Phone.THREE_POINTS_ICON", {
            Resolution.FHD: [2391, 95, Offset.NONE],
            Resolution.QHD: [3215, 126, Offset.NONE]
        })
        MAIL_EX = PixelDef("", Position.R, AspectRatio.U, "Phone.MAIL_EX", {
            Resolution.FHD: [2529, 252, Offset.NONE],
            Resolution.QHD: [3398, 336, Offset.NONE]
        })
        NOTICE_EX = PixelDef("", Position.R, AspectRatio.U, "Phone.NOTICE_EX", {
            Resolution.FHD: [2529, 355, Offset.NONE],
            Resolution.QHD: [3398, 473, Offset.NONE]
        })

        ASSIGNMENTS_EX = PixelDef("", Position.R, AspectRatio.U, "Phone.ASSIGNMENTS_EX", {
            Resolution.FHD: [2424, 317, Offset.NONE],
            Resolution.QHD: [3258, 423, Offset.NONE],
        })
        ACHIEVEMENTS_EX = PixelDef("", Position.R, AspectRatio.U, "Phone.ACHIEVEMENTS_EX", {
            Resolution.FHD: [2424, 447, Offset.NONE],
            Resolution.QHD: [3258, 596, Offset.NONE],
        })

        # The three points and their menu
        THREE_POINTS_EX = PixelDef("", Position.R, AspectRatio.U, "Phone.THREE_POINTS_EX", {
            Resolution.FHD: [2412, 89, Offset.NONE],
            Resolution.QHD: [3243, 118, Offset.NONE],
        })
        # Its lowest button, slightly see-through
        PROFILE_MENU_VARIATION = 12
        PROFILE_MENU = PixelDef("0xDFDFDF", Position.R, AspectRatio.U, "Phone.PROFILE_MENU", {
            Resolution.FHD: [2080, 356, Offset.NONE],
            Resolution.QHD: [2800, 475, Offset.NONE],
        })
        PROFILE = PixelDef("", Position.R, AspectRatio.U, "Phone.PROFILE", {
            Resolution.FHD: [2222, 140, Offset.NONE],
            Resolution.QHD: [2990, 187, Offset.NONE],
        })
        PROFILE_EX = PixelDef("", Position.R, AspectRatio.U, "Phone.PROFILE_EX", {
            Resolution.FHD: [2378, 116, Offset.NONE],
            Resolution.QHD: [3197, 155, Offset.NONE],
        })

    @classmethod
    def EscapeRewardScreen(cls, delay=2000):
        if cls.REWARDS_SCREEN.Wait(delay):
            Click(cls.REWARDS_SCREEN)
            Click(cls.REWARDS_SCREEN, 300)

    # PHONE RELATED STUFF

    @classmethod
    def OpenPhone(cls):
        OpenByKey(Key.Phone, Game.Phone.THREE_POINTS_ICON, Game.UI.CHARA_ICON, 5000, 50, 500)

    @classmethod
    def BackToPhone(cls):
        # Esc would open the phone from the open world, although no step needed it
        if IsInScreen(Game.UI.CHARA_ICON, 25):
            return
        BackToScreen(Game.Phone.THREE_POINTS_ICON, 6, 2000, 250)

    @classmethod
    def PhoneEXChecker(cls):
        Logger.Log("+=+=+ PhoneEXChecker +=+=+", LogLevel.DEBUG)
        return FindExclamation(cls.UI.PHONE_EX)

    @classmethod
    def MailEXChecker(cls, delay=200):
        Logger.Log("+=+=+ MailEXChecker +=+=+", LogLevel.DEBUG)
        return FindExclamation(cls.Phone.MAIL_EX, delay)

    @classmethod
    def NoticeEXChecker(cls, delay=200):
        Logger.Log("+=+=+ NoticeEXChecker +=+=+", LogLevel.DEBUG)
        return FindExclamation(cls.Phone.NOTICE_EX, delay)

    @classmethod
    def AssignmentsEXChecker(cls, delay=200):
        Logger.Log("+=+=+ AssignmentsEXChecker +=+=+", LogLevel.DEBUG)
        return FindExclamation(cls.Phone.ASSIGNMENTS_EX, delay)

    @classmethod
    def AchievementsEXChecker(cls, delay=200):
        Logger.Log("+=+=+ AchievementsEXChecker +=+=+", LogLevel.DEBUG)
        return FindExclamation(cls.Phone.ACHIEVEMENTS_EX, delay)

    @classmethod
    def ThreePointsEXChecker(cls, delay=200):
        Logger.Log("+=+=+ ThreePointsEXChecker +=+=+", LogLevel.DEBUG)
        return FindExclamation(cls.Phone.THREE_POINTS_EX, delay)

    @classmethod
    def ProfileEXChecker(cls, delay=200):
        Logger.Log("+=+=+ ProfileEXChecker +=+=+", LogLevel.DEBUG)
        return FindExclamation(cls.Phone.PROFILE_EX, delay)

    # INGAME RELATED STUFF

    @classmethod
    def GuideEXChecker(cls, delay=200):
        Logger.Log("+=+=+ GuideEXChecker +=+=+", LogLevel.DEBUG)
        return FindExclamation(cls.UI.GUIDE_EX, delay)

    @classmethod
    def BattlePassIconPositionChecker(cls) -> bool:
        Logger.Log("+=+=+ Checking BattlePassIconPositionChecker +=+=+", LogLevel.VERBOSE)
        return not cls.UI.EVENTS_ICON.Wait(100)

    @classmethod
    def BattlePassEXChecker(cls):
        Logger.Log("+=+=+ BattlePassEXChecker +=+=+", LogLevel.DEBUG)
        if cls.BattlePassIconPositionChecker():
            Logger.Log("BattlePass in normal Position.", LogLevel.VERBOSE)
            return FindExclamation(cls.UI.BP_EX)
        Logger.Log("No Battlepass currently available.", LogLevel.WARN)
        return None

    # The account's end screen: 0 bag, 1 events
    @staticmethod
    def EndScreenChoice() -> int:
        return IniValidator.ValidateNumberOption(AccountSettings.Read("end_screen", 0), 1)

    @classmethod
    def OpenEndScreen(cls) -> str:
        endScreen = cls.EndScreenChoice()

        if endScreen == 1:
            SendKey(Key.Events)
            return "Event Screen"
        SendKey(Key.Bag)
        return "Bag"
