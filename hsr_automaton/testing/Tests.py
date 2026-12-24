from automaton_commons.gui.GuiBridge import GuiBridge
from automaton_commons.LibCommon import MouseWheel
from automaton_commons.screen.capture.LibScreen import GetGameCenter
from automaton_commons.screen.input.GameInput import MouseMove
from automaton_commons.screen.navigation.ScreenNav import BackToScreen, OpenByKey
from hsr_automaton.Constants import GuideTab, SurvivalIndexOption
from hsr_automaton.screen.Offset import Offset
from hsr_automaton.types.StageDatabase import StageDatabase
from hsr_automaton.types.StageTypeDatabase import StageType, StageTypeDatabase
from hsr_automaton.ui_navigation.Game import Game
from hsr_automaton.ui_navigation.Guide import Guide
from hsr_automaton.utils.hotkeys.Key import Key
from yorha import Sleep

# =======================================
# What the HOTKEY calls
# =======================================


def TestFunction():
    pass


def TestGuideTabs():
    Guide.Open()
    tabAmount = len([
        GuideTab.DAILY_TRAINING,
        GuideTab.SURVIVAL_INDEX,
        GuideTab.COSMIC_STRIFE,
        GuideTab.TREASURES_LIGHTWARD,
        GuideTab.TRAILBLAZE_EXPERIENCE])
    for index in range(1, tabAmount + 1):
        Guide.ClickOnTab(index)
        Sleep(500)


def TestGuideStageTypes():
    for index in range(1, 8):
        OpenByKey(Key.Guide, Guide.IPC_ICON, Game.UI.CHARA_ICON, 5000, 50, 20000, 0, 10)
        Guide.ClickOnTab(GuideTab.SURVIVAL_INDEX)
        Guide.ClickOnStageType(index)
        Sleep(1000)
        BackToScreen(Game.UI.CHARA_ICON, 10, 500, 400)


# Scroll test over every stage of every Survival Index stage type, one second after each scroll.
# Needs the game in the open world. Uncomment the MsgBox below to step through it (No stops the test).
def TestGuideScrollAll():
    stageDB = StageDatabase.GetInstance()
    stageTypeDB = StageTypeDatabase.GetInstance()
    rowPx = Offset.GUIDE_STAGE_BTN_Y.Get()

    # stage type -> its option in the Survival Index, in on-screen order
    types = [
        [StageType.ORNAMENT_EXTRACTION, SurvivalIndexOption.ORNAMENT_EXTRACTION],
        [StageType.CALYX_GOLD,          SurvivalIndexOption.CALYX_GOLD],
        [StageType.CALYX_CRIMSON,       SurvivalIndexOption.CALYX_CRIMSON],
        [StageType.STAGNANT_SHADOW,     SurvivalIndexOption.STAGNANT_SHADOW],
        [StageType.CAVERN_OF_CORROSION, SurvivalIndexOption.CAVERN_OF_CORROSION],
        [StageType.ECHO_OF_WAR,         SurvivalIndexOption.ECHO_OF_WAR]
    ]

    OpenByKey(Key.Guide, Guide.IPC_ICON, Game.UI.CHARA_ICON, 5000, 50, 20000, 0, 10)
    Guide.ClickOnTab(GuideTab.SURVIVAL_INDEX)

    for entry in types:
        typeID = entry[0]
        typeName = stageTypeDB.GetNameByID(typeID)  # noqa: F841 - only read by the commented-out step-through block
        count = stageDB.CountByTypeID(typeID)

        Guide.ClickOnStageType(entry[1])

        # the wheel only scrolls the list while the mouse is over it
        MouseMove(GetGameCenter()[0], GetGameCenter()[1], 0)
        Sleep(500)

        for stageID in range(1, count + 1):
            index = Guide.GetButtonIndex(typeID, stageID)
            notches = Guide.ScrollStageList(typeID, index, rowPx)

            # answer := MsgBox(typeName ": looking for id " A_Index "/" count
            #     " (" stageDB.GetNameByID(typeID, A_Index) ")`n"
            #     "button index " index ", scrolled " notches " notches`n`n"
            #     "Continue?", "Guide scroll test", "YesNo")

            # back to the top, exactly as far as it went
            if notches > 0:
                MouseWheel("WheelUp", notches)
            Sleep(1000)

            # if answer = "No" {
            #     return
            # }
    GuiBridge.Alert("Every stage tested.")
