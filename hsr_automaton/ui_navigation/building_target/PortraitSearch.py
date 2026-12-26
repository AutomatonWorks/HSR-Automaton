import numpy as np

# The columns sit on fractions of a pixel, so one character differs by up to 7 between two of them; others start at 23
MAX_DIFFERENCE = 12
COLUMN_SLACK = 2
PIXEL_STEP = 3


def Difference(first, second) -> float:
    return float(np.abs(first.astype(np.int16) - second.astype(np.int16)).mean())


# [x, y] of the portrait's best match inside the picture, None when no card is close enough.
# portraitX is where it was cut out, columnPx the way from one column to the next.
def FindPortrait(picture, portrait, portraitX: int, columnPx: int) -> list[int] | None:
    height, width = portrait.shape[:2]
    needle = portrait[::PIXEL_STEP, ::PIXEL_STEP].astype(np.int16)
    haystack = picture.astype(np.int16)
    if haystack.shape[0] < height:
        return None
    best = None
    for x in _ColumnStarts(haystack.shape[1] - width, portraitX, columnPx):
        strip = haystack[:, x:(x + width):PIXEL_STEP]
        rows = np.lib.stride_tricks.sliding_window_view(strip, height, axis=0)[..., ::PIXEL_STEP]
        differences = np.abs(rows - needle.transpose(1, 2, 0)).mean(axis=(1, 2, 3))
        y = int(differences.argmin())
        if (best is None) or (differences[y] < best[0]):
            best = (float(differences[y]), x, y)
    if (best is None) or (best[0] > MAX_DIFFERENCE):
        return None
    return [best[1], best[2]]


def _ColumnStarts(lastX: int, portraitX: int, columnPx: int) -> list[int]:
    columns = range(-(portraitX // columnPx) - 1, ((lastX - portraitX) // columnPx) + 2)
    starts = [portraitX + (column * columnPx) + slack for column in columns
              for slack in range(-COLUMN_SLACK, COLUMN_SLACK + 1)]
    return [x for x in starts if (0 <= x <= lastX)]


# The middle [x, y] of the first solid disc of the colour, None without one. Single pixels of a portrait can share it.
def FindDisc(picture, color: str, size: int) -> list[int] | None:
    value = int(color, 16)
    isColor = np.all(picture[:, :, :3] == (value & 255, (value >> 8) & 255, value >> 16), axis=2)
    for y, x in np.argwhere(isColor):
        left = max(int(x) - size, 0)
        rows, columns = np.nonzero(isColor[y:(y + size), left:(x + size)])
        if len(rows) >= ((size * size) // 4):
            return [left + int((columns.min() + columns.max()) // 2), int(y) + int((rows.min() + rows.max()) // 2)]
    return None
