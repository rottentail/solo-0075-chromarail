from .clock import duration, timestamp
from .diagnostics import count_frame
from .geometry import region, span


def scan(clip, start, stop, coordinates, source, target):
    rect = region(clip.format, coordinates)
    rows = []
    for frame in span(clip, start, stop):
        counts = count_frame(clip, frame, rect, source, target)
        rows.append({**timestamp(frame, clip.format.rate), **counts})
    return {'roi': rect, 'start': start, 'stop': stop,
            'duration': duration(start, stop, clip.format.rate), 'rows': rows}
