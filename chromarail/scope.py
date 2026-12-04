from .clock import timestamp
from .color import sample
from .geometry import indices, region
from .histogram import Histogram
from .waveform import Waveform


def measure(clip, frame, coordinates, source, target):
    rect = region(clip.format, coordinates)
    readings = clip.frame(frame)
    source_hist, target_hist = Histogram(), Histogram()
    source_wave, target_wave = (Waveform(rect[2] - rect[0]) for _ in range(2))
    gamut = 0
    for x, index in indices(clip.format.width, rect):
        codes = tuple(p[index] for p in readings)
        result = sample(codes, source, target)
        gamut += any(result.clipped_rgb)
        source_hist.add(codes, result.input_outside)
        target_hist.add(result.target, (0, 0, 0))
        source_wave.add(x, codes[0])
        target_wave.add(x, result.target[0])
    return {**timestamp(frame, clip.format.rate), 'roi': rect, 'rgb_clipped': gamut,
            'pixels': (rect[2] - rect[0]) * (rect[3] - rect[1]), 'columns': source_wave.columns,
            'source': source_hist.result(), 'target': target_hist.result(),
            'source_wave': source_wave.points(), 'target_wave': target_wave.points()}
