from dataclasses import dataclass
from fractions import Fraction

from .errors import Rejected

MAX_FRAMES = 240
MAX_WIDTH, MAX_HEIGHT = 320, 180
MAX_SOURCE = MAX_WIDTH * MAX_HEIGHT * 3 * MAX_FRAMES + 65536


@dataclass(frozen=True)
class Format:
    width: int
    height: int
    rate: Fraction
    tags: tuple[str, ...] = ()

    @property
    def pixels(self):
        return self.width * self.height

    def header(self):
        parts = ['YUV4MPEG2', f'W{self.width}', f'H{self.height}',
                 f'F{self.rate.numerator}:{self.rate.denominator}', 'Ip', 'A1:1', 'C444',
                 *self.tags]
        return (' '.join(parts) + '\n').encode('ascii')


def read_header(line):
    try:
        magic, *parts = line.decode('ascii').strip().split()
        if magic != 'YUV4MPEG2':
            raise ValueError
        fields, tags = {}, []
        for part in parts:
            if part.startswith('X'):
                tags.append(part)
            elif part[0] in fields or part[0] not in 'WHFIAC':
                raise ValueError
            else:
                fields[part[0]] = part[1:]
        width, height = int(fields['W']), int(fields['H'])
        num, den = map(int, fields['F'].split(':'))
        rate = Fraction(num, den)
        if (not 1 <= width <= MAX_WIDTH or not 1 <= height <= MAX_HEIGHT
                or not 1 <= rate <= 60 or not 1 <= num <= 120000 or not 1 <= den <= 120000
                or fields.get('A', '1:1') != '1:1' or fields.get('I') != 'p'
                or fields.get('C') != '444'):
            raise ValueError
    except (ValueError, KeyError, ZeroDivisionError) as exc:
        raise Rejected('需要逐行方形像素 C444 Y4M，尺寸至多 320×180，帧率 1–60') from exc
    return Format(width, height, rate, tuple(tags))
