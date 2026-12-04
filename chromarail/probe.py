from .clock import timestamp
from .color import sample
from .geometry import point


def probe(clip, frame, x, y, source, target):
    offset = point(clip.format.width, clip.format.height, x, y)
    codes = tuple(plane[offset] for plane in clip.frame(frame))
    result = sample(codes, source, target)
    return {**timestamp(frame, clip.format.rate), 'point': [x, y], 'source': codes,
            'outside': result.input_outside, 'rgb': result.input_rgb, 'clipping': result.clipped_rgb,
            'target': result.target, 'target_rgb': result.target_rgb}
