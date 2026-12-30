from automaton_commons.screen.capture.LibScreen import Resolution
from automaton_commons.screen.resolution.OffsetDef import OffsetDef


class Offset:
    NONE = 0
    LEFT = OffsetDef({
        Resolution.FHD: 72,
        Resolution.QHD: 94
    })
    ONE = OffsetDef({
        Resolution.FHD: 1,
        Resolution.QHD: 1
    })
    GUIDE_TAB = OffsetDef({
        Resolution.FHD: 119,
        Resolution.QHD: 159
    })
    GUIDE_OPTION = OffsetDef({
        Resolution.FHD: 132,
        Resolution.QHD: 176
    })
    # From one column of the Character Catalog to the next
    CATALOG_COLUMN = OffsetDef({
        Resolution.FHD: 148,
        Resolution.QHD: 197
    })
    # The round pin on the building target's card
    TARGET_PIN = OffsetDef({
        Resolution.FHD: 30,
        Resolution.QHD: 40
    })
    # From the middle of that pin to the part of the portrait that no badge covers
    PORTRAIT_LEFT = OffsetDef({
        Resolution.FHD: 100,
        Resolution.QHD: 133
    })
    PORTRAIT_TOP = OffsetDef({
        Resolution.FHD: 49,
        Resolution.QHD: 65
    })
    PORTRAIT_W = OffsetDef({
        Resolution.FHD: 83,
        Resolution.QHD: 110
    })
    PORTRAIT_H = OffsetDef({
        Resolution.FHD: 59,
        Resolution.QHD: 78
    })
    # The width of one digit in the amounts at the top right
    AMOUNT_DIGIT = OffsetDef({
        Resolution.FHD: 13,
        Resolution.QHD: 17
    })
    # The Reserved Trailblaze Power stands right-aligned in a box of fixed size: both ends of its digits' area,
    # measured back from the first digit of the power
    RESERVE_LEFT = OffsetDef({
        Resolution.FHD: 167,
        Resolution.QHD: 223
    })
    RESERVE_RIGHT = OffsetDef({
        Resolution.FHD: 87,
        Resolution.QHD: 118
    })
    # What is read around the power's own digits, clear of its icon and its +
    POWER_PAD_LEFT = OffsetDef({
        Resolution.FHD: 10,
        Resolution.QHD: 13
    })
    POWER_PAD_RIGHT = OffsetDef({
        Resolution.FHD: 4,
        Resolution.QHD: 6
    })
    # From the end of the power to the middle of its +
    POWER_REFILL = OffsetDef({
        Resolution.FHD: 28,
        Resolution.QHD: 37
    })
    # The width of one number in the team setup
    TEAM_TAB = OffsetDef({
        Resolution.FHD: 120,
        Resolution.QHD: 160
    })
    # From one support character to the next in their list
    SUPPORT_ROW = OffsetDef({
        Resolution.FHD: 138,
        Resolution.QHD: 184
    })
    # The height of a row's "..." button. The next three are measured from its middle.
    SUPPORT_MENU = OffsetDef({
        Resolution.FHD: 28,
        Resolution.QHD: 37
    })
    SUPPORT_CLICK = OffsetDef({
        Resolution.FHD: 38,
        Resolution.QHD: 50
    })
    # Up to the swap icon in the corner of the portrait
    SUPPORT_SWAP_TOP = OffsetDef({
        Resolution.FHD: 96,
        Resolution.QHD: 128
    })
    SUPPORT_SWAP_SIZE = OffsetDef({
        Resolution.FHD: 23,
        Resolution.QHD: 31
    })
    # The space between two digits of the cost line
    DIGIT_GAP = OffsetDef({
        Resolution.FHD: 4,
        Resolution.QHD: 5
    })
    # The stage screen's panel is narrower at 16:9: what its left edge moves on top of the usual shift, and its middle
    STAGE_PANEL_LEFT = OffsetDef({
        Resolution.FHD: -257,
        Resolution.QHD: -343
    })
    STAGE_PANEL_MIDDLE = OffsetDef({
        Resolution.FHD: -128,
        Resolution.QHD: -171
    })
    # How far the cost line of a quick refill moves the attempts up
    COST_LINE = OffsetDef({
        Resolution.FHD: 44,
        Resolution.QHD: 58
    })
    # How far down everything above Challenge stands when only one attempt is possible: the slider is gone then
    NO_SLIDER = OffsetDef({
        Resolution.FHD: 100,
        Resolution.QHD: 134
    })
    # The same with no attempt left: the refill switch is gone too
    NO_ATTEMPTS = OffsetDef({
        Resolution.FHD: 138,
        Resolution.QHD: 185
    })
    # From one card of Daily Training to the next
    DAILY_CARD = OffsetDef({
        Resolution.FHD: 335,
        Resolution.QHD: 447
    })
    # From one activity reward of Daily Training to the next
    DAILY_REWARD = OffsetDef({
        Resolution.FHD: 243,
        Resolution.QHD: 325
    })
    GUIDE_STAGE_BTN_Y = OffsetDef({
        Resolution.FHD: 134,
        Resolution.QHD: 179
    })
    GUIDE_STAGE_BTN_Y_ECHO = OffsetDef({
        Resolution.FHD: 198,
        Resolution.QHD: 264
    })
    # From the middle of an empty slot's plus to the middle of its arms
    TEAM_PLUS_ARM = OffsetDef({
        Resolution.FHD: 19,
        Resolution.QHD: 25
    })
    # From the middle of an empty Ornament Extraction slot to the plain background beside its icon
    # In the Preset Lineup list: from card to card, a card's height, and from its top down to the lineup's name
    LINEUP_PITCH = OffsetDef({
        Resolution.FHD: 206,
        Resolution.QHD: 275
    })
    LINEUP_CARD = OffsetDef({
        Resolution.FHD: 192,
        Resolution.QHD: 256
    })
    LINEUP_NAME = OffsetDef({
        Resolution.FHD: 24,
        Resolution.QHD: 33
    })
    ORNAMENT_SLOT_SIDE = OffsetDef({
        Resolution.FHD: 16,
        Resolution.QHD: 22
    })
    # The strip around the middle of the "Enter" button that is searched for its label
    GUIDE_ENTER_W = OffsetDef({
        Resolution.FHD: 188,
        Resolution.QHD: 250
    })
    # How far the stage list moves per wheel notch
    GUIDE_NOTCH = OffsetDef({
        Resolution.FHD: 33,
        Resolution.QHD: 44
    })
    # The height of a group header in the stage list
    GUIDE_HEADER = OffsetDef({
        Resolution.FHD: 53,
        Resolution.QHD: 71
    })
    # From the mark on a card's top right corner to a point inside the card
    NOTICE_CARD_X = OffsetDef({
        Resolution.FHD: 112,
        Resolution.QHD: 150
    })
    NOTICE_CARD_Y = OffsetDef({
        Resolution.FHD: 45,
        Resolution.QHD: 60
    })
    # The salvage list keeps its left edge and drops 5 columns at 1080, 6 at 1440
    SALVAGE_GRID_COLUMNS = OffsetDef({
        Resolution.FHD: 624,
        Resolution.QHD: 998
    })
    # The icons left of a leveled relic move by half of what the middle of the screen moves
    LEVEL_UP_ICONS = OffsetDef({
        Resolution.FHD: 160,
        Resolution.QHD: 220
    })
