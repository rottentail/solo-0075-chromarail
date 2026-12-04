from .errors import Rejected, integer


def point(width, height, x, y):
    if not (0 <= integer(x, '横坐标') < width and 0 <= integer(y, '纵坐标') < height):
        raise Rejected('采样位置超出画幅')
    return y * width + x


def region(fmt, coordinates):
    if coordinates is None:
        return (0, 0, fmt.width, fmt.height)
    if not isinstance(coordinates, list) or len(coordinates) != 4:
        raise Rejected('选区由左、上、右、下四个整数构成')
    x0, y0, x1, y1 = (integer(v, '选区边界') for v in coordinates)
    if not (0 <= x0 < x1 <= fmt.width and 0 <= y0 < y1 <= fmt.height):
        raise Rejected('选区需要非空并位于画幅内')
    return x0, y0, x1, y1


def indices(width, rect):
    x0, y0, x1, y1 = rect
    for y in range(y0, y1):
        for x in range(x0, x1):
            yield x - x0, y * width + x


def span(clip, start, stop):
    if not 0 <= integer(start, '区间起点') < integer(stop, '区间终点') <= len(clip.offsets):
        raise Rejected('画格区间为空或超出素材范围')
    return range(start, stop)
