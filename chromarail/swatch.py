from fractions import Fraction

from .clip import y4m
from .color import code_rgb
from .encoding import Encoding
from .format import Format

SWATCHES = ((.93, .82, .68), (.93, .43, .38), (.16, .55, .42), (.14, .28, .64),
            (.89, .67, .18), (.47, .32, .62), (.79, .53, .35), (.79, .78, .65))
LABELS = {'copper': '铜光校准条', 'steps': '灰阶边界样带', 'chroma': '漂移色差信号'}


def signal(name, index, x, y):
    if name == 'steps':
        y_code = (0, 15, 16, 17, 64, 127, 234, 235, 236, 255)[min(9, x // 16)]
        return y_code, 128 + ((y // 15) % 3 - 1) * 12, 128
    if name == 'chroma':
        moving = abs(x - (24 + 7 * index) % 160) < 13 and 32 <= y < 56
        return (114, 245 if moving else 128, 14 if moving else 128)
    if y >= 63:
        return 16 + (x // 4) * 5, 128, 128
    if y >= 48:
        return (246, 128, 128) if abs(x - 15 - index * 5) < 6 else (36, 128, 128)
    return code_rgb(SWATCHES[x // 20], Encoding('601', 'studio'))


def frame(name, fmt, index):
    planes = [bytearray() for _ in range(3)]
    for y in range(fmt.height):
        for x in range(fmt.width):
            for plane, value in zip(planes, signal(name, index, x, y)):
                plane.append(value)
    return tuple(map(bytes, planes))


def demo(name):
    fmt = Format(160, 90, Fraction(24000, 1001), Encoding('601', 'studio').tags)
    return y4m(fmt, (frame(name, fmt, i) for i in range(28)))
