import io
import json
import zipfile
import zlib

from . import bundle
from .clip import parse
from .clock import duration
from .encoding import encoding
from .errors import Rejected, integer
from .format import MAX_SOURCE
from .records import digest, keyed


def unpack(payload):
    try:
        with zipfile.ZipFile(io.BytesIO(payload)) as archive:
            if sorted(archive.namelist()) != sorted((bundle.MANIFEST, bundle.VIDEO)):
                raise Rejected('交接包需要恰好一份凭条和一份视频')
            limits = {bundle.MANIFEST: 65536, bundle.VIDEO: MAX_SOURCE}
            for entry in archive.infolist():
                if entry.file_size > limits[entry.filename]:
                    raise Rejected('交接成员超出容量上限')
            return json.loads(archive.read(bundle.MANIFEST)), archive.read(bundle.VIDEO)
    except (zipfile.BadZipFile, UnicodeError, json.JSONDecodeError, RuntimeError, ValueError,
            NotImplementedError, EOFError, zlib.error) as exc:
        if isinstance(exc, Rejected):
            raise
        raise Rejected('无法解析交接包') from exc


def valid_identity(record):
    return isinstance(record, dict) and keyed({k: v for k, v in record.items() if k != 'id'}) == record


def inspect(payload):
    record, video = unpack(payload)
    if not valid_identity(record) or record.get('schema') != bundle.SCHEMA:
        raise Rejected('凭条编号或版本不一致')
    if record.get('video_sha256') != digest(video):
        raise Rejected('视频文件摘要不一致')
    revision = record.get('interpretation')
    if not valid_identity(revision):
        raise Rejected('编码解释编号不一致')
    encoding(revision.get('source'))
    target = encoding(revision.get('target'))
    clip = parse(video)
    fmt = clip.format
    start, stop = integer(record.get('start'), '起点'), integer(record.get('stop'), '终点')
    if not (0 <= start < stop and stop - start == len(clip.offsets)):
        raise Rejected('交付帧数与凭条区间不符')
    shape = {'width': fmt.width, 'height': fmt.height, 'fps': [fmt.rate.numerator, fmt.rate.denominator]}
    if record.get('format') != shape or record.get('duration') != duration(start, stop, fmt.rate):
        raise Rejected('交付画幅、速率或时长与凭条不符')
    if fmt.tags != target.tags:
        raise Rejected('交付料头与目标编码解释不符')
    expected = record.get('frame_sha256')
    if not isinstance(expected, list) or stop - start != len(expected):
        raise Rejected('凭条逐帧摘要缺失')
    minima, maxima = [255] * 3, [0] * 3
    for i, expected_hash in enumerate(expected):
        planes = clip.frame(i)
        if digest(b''.join(planes)) != expected_hash:
            raise Rejected(f'交付画格 {i} 的摘要不一致')
        for lane, (plane, (lo, hi)) in enumerate(zip(planes, target.limits)):
            low, high = min(plane), max(plane)
            if low < lo or high > hi:
                raise Rejected(f'交付画格 {i} 含量程外码值')
            minima[lane], maxima[lane] = min(minima[lane], low), max(maxima[lane], high)
    return {'receipt': record, 'frames': stop - start, 'min': minima, 'max': maxima}
