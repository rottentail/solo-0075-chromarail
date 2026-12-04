from dataclasses import asdict, dataclass

from .errors import Rejected

MATRICES = {'601': (.299, .114), '709': (.2126, .0722)}
RANGES = {'studio': (16, 219, 224), 'full': (0, 255, 255)}


@dataclass(frozen=True)
class Encoding:
    matrix: str
    range: str

    @property
    def limits(self):
        return ((16, 235), (16, 240), (16, 240)) if self.range == 'studio' else ((0, 255),) * 3

    @property
    def tags(self):
        return (f'XCOLORRANGE={"LIMITED" if self.range == "studio" else "FULL"}',
                f'XCHROMARAILMATRIX={self.matrix}')

    def data(self):
        return asdict(self)


def encoding(data):
    if not isinstance(data, dict):
        raise Rejected('编码解释需要矩阵和量程')
    matrix, code_range = data.get('matrix'), data.get('range')
    if matrix not in ('601', '709') or code_range not in ('full', 'studio'):
        raise Rejected('支持 601 / 709 矩阵以及全幅 / 演播量程')
    return Encoding(matrix, code_range)
