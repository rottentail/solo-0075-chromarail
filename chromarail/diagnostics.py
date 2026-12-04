from .color import sample
from .geometry import indices


def count_frame(clip, frame, rect, source, target):
    planes = clip.frame(frame)
    source_outside, clipping, union = 0, 0, 0
    for _, index in indices(clip.format.width, rect):
        result = sample(tuple(p[index] for p in planes), source, target)
        outside = any(result.input_outside)
        clip_rgb = any(result.clipped_rgb)
        source_outside += outside
        clipping += clip_rgb
        union += outside or clip_rgb
    return {'code_pixels': source_outside, 'rgb_pixels': clipping, 'flagged_pixels': union}
