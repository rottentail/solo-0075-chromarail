from .color import sample


def target_frame(planes, source, target):
    output = [bytearray() for _ in planes]
    for codes in zip(*planes):
        values = sample(codes, source, target).target
        for plane, value in zip(output, values):
            plane.append(value)
    return tuple(map(bytes, output))
