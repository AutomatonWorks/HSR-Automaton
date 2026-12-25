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
    # From the mark on a card's top right corner to a point inside the card
    NOTICE_CARD_X = OffsetDef({
        Resolution.FHD: 112,
        Resolution.QHD: 150
    })
    NOTICE_CARD_Y = OffsetDef({
        Resolution.FHD: 45,
        Resolution.QHD: 60
    })
