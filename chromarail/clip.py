from dataclasses import dataclass
from hashlib import sha256

from .errors import Rejected, integer
from .format import Format, MAX_FRAMES, MAX_SOURCE, read_header


@dataclass(frozen=True)
class Clip:
    data: bytes
    format: Format
    offsets: tuple[int, ...]
    key: str

    def frame(self, index):
        if not 0 <= integer(index, '画格') < len(self.offsets):
            raise Rejected('画格超出素材范围')
        offset = self.offsets[index]
        size = self.format.pixels
        return tuple(self.data[offset + i * size:offset + (i + 1) * size] for i in range(3))

    def info(self):
        f = self.format
        return {'id': self.key, 'width': f.width, 'height': f.height, 'frames': len(self.offsets),
                'fps': [f.rate.numerator, f.rate.denominator], 'tags': list(f.tags)}


def parse(data):
    end = data.find(b'\n', 0, 1024)
    if end < 0 or len(data) > MAX_SOURCE:
        raise Rejected('无法读取料头，或素材超出容量上限')
    fmt = read_header(data[:end])
    cursor = end + 1
    offsets = []
    while cursor < len(data):
        if data[cursor:cursor + 6] != b'FRAME\n':
            raise Rejected('基线仅支持无附加字段的 FRAME 记录')
        cursor += 6
        offsets.append(cursor)
        cursor += fmt.pixels * 3
        if cursor > len(data) or len(offsets) > MAX_FRAMES:
            raise Rejected('画格字节不完整，或画格数超过 240')
    if not offsets:
        raise Rejected('素材内没有画格')
    return Clip(data, fmt, tuple(offsets), sha256(data).hexdigest())


def y4m(fmt, frames):
    data = bytearray(fmt.header())
    for frame in frames:
        data.extend(b'FRAME\n')
        for plane in frame:
            data.extend(plane)
    return bytes(data)
