from dataclasses import replace

from . import bundle
from .clip import y4m
from .clock import duration
from .encoding import encoding
from .geometry import span
from .records import digest, keyed
from .recode import target_frame


def materialize(vault, clip, revision, start, stop):
    interval = span(clip, start, stop)
    source, target = encoding(revision['source']), encoding(revision['target'])
    hashes = []

    def frames():
        for index in interval:
            frame = target_frame(clip.frame(index), source, target)
            hashes.append(digest(b''.join(frame)))
            yield frame

    fmt = replace(clip.format, tags=target.tags)
    video = y4m(fmt, frames())
    record = keyed({'schema': bundle.SCHEMA, 'interpretation': revision,
                    'start': start, 'stop': stop, 'duration': duration(start, stop, fmt.rate),
                    'format': {'width': fmt.width, 'height': fmt.height,
                               'fps': [fmt.rate.numerator, fmt.rate.denominator]},
                    'video_sha256': digest(video), 'frame_sha256': hashes})
    vault.put('masters', record['id'], '.zip', bundle.pack(record, video))
    return record
