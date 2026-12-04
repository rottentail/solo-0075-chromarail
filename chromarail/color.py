from dataclasses import dataclass
from functools import lru_cache
from math import floor

from .encoding import MATRICES, RANGES


def signal_rgb(codes, enc):
    y, cb, cr = codes
    black, luma, chroma = RANGES[enc.range]
    yr, pb, pr = (y - black) / luma, (cb - 128) / chroma, (cr - 128) / chroma
    kr, kb = MATRICES[enc.matrix]
    kg = 1 - kr - kb
    r, b = yr + 2 * (1 - kr) * pr, yr + 2 * (1 - kb) * pb
    return r, (yr - kr * r - kb * b) / kg, b


def clipped(rgb):
    return tuple(max(0., min(1., value)) for value in rgb)


def code_rgb(rgb, enc):
    r, g, b = rgb
    kr, kb = MATRICES[enc.matrix]
    black, luma, chroma = RANGES[enc.range]
    y = kr * r + (1 - kr - kb) * g + kb * b
    values = (y * luma + black, (b - y) / (2 * (1 - kb)) * chroma + 128,
              (r - y) / (2 * (1 - kr)) * chroma + 128)
    return tuple(max(lo, min(hi, floor(value + .5)))
                 for value, (lo, hi) in zip(values, enc.limits))


def outside(codes, encoding):
    return tuple(-1 if value < lo else 1 if value > hi else 0
                 for value, (lo, hi) in zip(codes, encoding.limits))


def display(rgb):
    return tuple(floor(component * 255 + .5) for component in clipped(rgb))


@dataclass(frozen=True)
class Sample:
    input_rgb: tuple
    input_outside: tuple
    clipped_rgb: tuple
    target: tuple
    target_rgb: tuple


@lru_cache(maxsize=16384)
def sample(codes, source, target):
    rgb = signal_rgb(codes, source)
    rgb_flags = tuple(-1 if v < -1e-10 else 1 if v > 1 + 1e-10 else 0 for v in rgb)
    output = code_rgb(clipped(rgb), target)
    return Sample(rgb, outside(codes, source), rgb_flags, output, signal_rgb(output, target))
