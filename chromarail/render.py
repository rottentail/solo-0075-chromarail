from .color import display, sample
from .errors import Rejected
from .png import rgb_image

VIEWS = ('source', 'target', 'mask')


def image(clip, index, source, target, view):
    if view not in VIEWS:
        raise Rejected('未知校样画面')
    pixels = bytearray()
    for codes in zip(*clip.frame(index)):
        item = sample(codes, source, target)
        if view == 'mask':
            dots = (247, 211, 60) if any(item.input_outside) else (183, 118, 248)
            if not any(item.input_outside) and not any(item.clipped_rgb):
                dots = (14, 20, 28)
        else:
            dots = display(item.input_rgb if view == 'source' else item.target_rgb)
        pixels.extend(dots)
    return rgb_image(clip.format.width, clip.format.height, pixels)
