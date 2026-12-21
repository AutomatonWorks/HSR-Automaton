from automaton_commons.gui.keyhints.KeyCapStyle import KeyCapStyle
from automaton_commons.utils.hotkeys.QoLKey import QoLKey


class KeyCaps:

    # HSR's UI font is DIN. Bahnschrift ships with Windows 10+ and is a DIN 1451 face; the game's own
    # font sits inside its asset bundles, so nothing is read from the install. Falls back to Segoe UI.
    FONT = "Bahnschrift"
    FONT_STYLE = 1

    # R and T: dark circle like the game's unlocked lock and trash icons, sized for them (31 px at 1080p).
    DARK = KeyCapStyle({
        "shape": "circle",
        "size": 24,
        "gap": 4,
        "fill": 0xFF121A2E,
        "accent": 0,
        "text": 0xFFFFFFFF,
        "font": FONT,
        "fontStyle": FONT_STYLE,
        "fontSize": 12,
        "textShiftY": 0.02,
        "pressedFill": 0xFF3A3D48,
        "pressedText": 0xFFFFFFFF,
    })

    # WASD cluster: light circles like the game's pill buttons (Smart Discard, Quick Select).
    WASD = KeyCapStyle({
        "shape": "circle",
        "size": 34,
        "gap": 4,
        "fill": 0xFFE2E2E6,
        "accent": 0,
        "text": 0xFF121212,
        "font": FONT,
        "fontStyle": FONT_STYLE,
        "fontSize": 15,
        "textShiftY": 0.02,
        "arrowColor": 0xFF5A5C66,
        "arrowSize": 10,
        "pressedFill": 0xFF121212,
        "pressedText": 0xFFE2E2E6,
        "pressedArrowColor": 0xFFE2E2E6,
    })

    # Like the game's own Q and E tab keys: black circle, thin gold ring, cream-gold letter. Sized to stack two.
    TAB = KeyCapStyle({
        "shape": "circle",
        "size": 26,
        "gap": 3,
        "fill": 0xFF0B0906,
        "ring": 0xFF98805A,
        "ringWidth": 2,
        "accent": 0,
        "text": 0xFFF8D890,
        "font": FONT,
        "fontStyle": FONT_STYLE,
        "fontSize": 12,
        "textShiftX": 0.038,     # 1 px right at 1080p (1 / size)
        "textShiftY": 0.058,     # 0.02 centering + 1 px down
        "arrowColor": 0xFFF8D890,
        "arrowSize": 9,
        "pressedFill": 0xFF3A2F1C,
        "pressedText": 0xFFF8D890,
    })

    # Q and E beside the character bubbles: the tab style, 50% bigger.
    # To resize: change size, then scale ringWidth (~ size / 13) and fontSize (~ size * 0.46) with it.
    # The cap grows around its anchor (CharacterBubbles.Q_HINT / E_HINT), so a bigger Q moves toward the first
    # bubble and the title text: shift Q_HINT if it overlaps. Caps are built at startup, so reload after editing.
    BUBBLE = KeyCapStyle({
        "shape": "circle",
        "size": 39,        # diameter in px at 1080p, scales with the game height (26 was the tab style)
        "gap": 4,
        "fill": 0xFF0B0906,
        "ring": 0xFF98805A,
        "ringWidth": 3,    # ring thickness in px at 1080p
        "accent": 0,
        "text": 0xFFF8D890,
        "font": FONT,
        "fontStyle": FONT_STYLE,
        "fontSize": 18,    # letter size in px at 1080p
        "textShiftX": 0.026,     # fractions of size: 1 px right at 1080p (1 / size)
        "textShiftY": 0.046,     # 0.02 centering + 1 px down
        "pressedFill": 0xFF3A2F1C,
        "pressedText": 0xFFF8D890,
    })

    # Small square straddling a button's corner, like the Genshin hints.
    # It grows around its anchor: if it drifts off the corner, move EnhanceScreen.HINT / RelicScreen.ACTION_HINT.
    # Caps are built at startup, so reload after editing.
    CORNER = KeyCapStyle({
        "shape": "rounded",
        "size": 28,        # side in px at 1080p, scales with the game height
        "gap": 4,
        "cornerRadius": 6,         # ~ size / 4.5
        "fill": 0xFFF6F6F6,
        "ring": 0xFF121212,
        "ringWidth": 2,
        "accent": 0,
        "text": 0xFF121212,
        "font": FONT,
        "fontStyle": FONT_STYLE,
        "fontSize": 15,        # ~ size * 0.55
        "textShiftX": -0.03,     # the F stem pulls the ink right
        "textShiftY": 0.03,
        "pressedFill": 0xFFBDBDC2,
        "pressedText": 0xFF121212,
    })

    @classmethod
    def WasdHint(cls, at) -> dict:
        return {
            "rows": [
                [QoLKey.Cap(QoLKey.Up, "up")],
                [QoLKey.Cap(QoLKey.Left, "left"), QoLKey.Cap(QoLKey.Down, "down"), QoLKey.Cap(QoLKey.Right, "right")],
            ],
            "at": at,
            "style": cls.WASD,
        }
