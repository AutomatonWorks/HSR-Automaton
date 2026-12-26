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
