# ==============================================
# App constants
# ==============================================

class App:
    name = "HSR-Automaton"
    gameExecutable = "StarRail.exe"
    minCommons = "2.79.23"
    # GitHub repo whose releases carry the exe (updates.AppUpdater)
    releaseRepo = "AutomatonWorks/HSR-Automaton"
    # turns on the account switcher button, its hotkeys and their settings; stays off until LoginManager can log
    # out and type an account, or a switch would mark the account active without logging into it
    accountSwitching = False
    ZOOM_AMOUNT = 50
    exclamationColor = "0xD52C2B"
    calendarUrl = "https://raw.githubusercontent.com/AutomatonWorks/API/main/hsr-calendar.json"


class Ini:
    class Accounts:
        NAME = "Accounts"

        class Section:
            ACCOUNT = "Account"

    class Config:
        NAME = App.name

        class Section:
            GENERAL = "General"
            GAME = "GameSettings"
            EVENT_REMINDERS = "EventReminders"
            GAME_KEYS = "GameKeySettings"
            HOTKEYS = "HotkeySettings"
            DEV = "Dev"

    class Events:
        NAME = "Events"

    class Save:
        NAME = App.name

        class Section:
            STATE = "State"


class Vector:
    X = 1
    Y = 2  # AHK wrote `y`; AHK names are case-insensitive and callers use Vector.Y


class GuideTab:
    DAILY_TRAINING = 1
    SURVIVAL_INDEX = 2
    COSMIC_STRIFE = 3
    TREASURES_LIGHTWARD = 4
    TRAILBLAZE_EXPERIENCE = 5


class SurvivalIndexOption:
    BUILD_TARGET = 1
    ORNAMENT_EXTRACTION = 2
    CALYX_GOLD = 3
    CALYX_CRIMSON = 4
    STAGNANT_SHADOW = 5
    CAVERN_OF_CORROSION = 6
    ECHO_OF_WAR = 7


class CosmicStrifeOption:
    CURRENCY_WARS = 1
    DIVERGENT_UNIVERSE = 2
