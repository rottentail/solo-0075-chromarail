from concurrent.futures import ThreadPoolExecutor
import json
import struct
import zlib
from tempfile import TemporaryDirectory
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from .bundle import pack
from .clip import parse, y4m
from .receipt import unpack
from .records import digest, keyed
from .server import StationServer
from .swatch import demo


def ensure(condition, message):
    if not condition:
        raise RuntimeError(message)


class Session:
    def __init__(self, port):
        self.url = f'http://127.0.0.1:{port}'

    def call(self, path, data=None, *, status=200):
        mime = 'application/octet-stream'
        if isinstance(data, dict):
            data, mime = json.dumps(data).encode(), 'application/json'
        request = Request(self.url + path, data, {'Content-Type': mime})
        try:
            response = urlopen(request, timeout=15)
        except HTTPError as exc:
            response = exc
        with response:
            ensure(response.status == status, f'{path}: {response.status} != {status}')
            if response.headers.get_content_type() == 'application/json':
                return json.load(response)
            return response.read()

    def setup(self, mode='studio'):
        self.clip = self.call('/api/demos/copper', b'')
        args = {'clip': self.clip['id'], 'source': {'matrix': '601', 'range': mode},
                'target': {'matrix': '709', 'range': 'studio'}}
        return self.call('/api/interpretations', args, status=201)

    def proof(self, revision, action, data, status=200):
        return self.call(f"/api/interpretations/{revision['id']}/{action}", data, status=status)

    def export(self, revision):
        master = self.proof(revision, 'master', {'start': 2, 'stop': 6})
        return master, self.call(f"/api/masters/{master['id']}")


def png_pixel(image, x, y):
    # The workstation emits filter-0 RGB rows with one IDAT chunk.
    width = struct.unpack_from('>I', image, 16)[0]
    size = struct.unpack_from('>I', image, 33)[0]
    pixels = zlib.decompress(image[41:41 + size])
    offset = y * (1 + 3 * width) + 1 + x * 3
    return tuple(pixels[offset:offset + 3])


def perform(api, name):
    revision = api.setup()
    if name == 'source':
        reused = api.call('/api/clips', demo('copper'), status=201)
        ensure(reused == api.clip and reused['frames'] == 28, '图卡与上传的身份不一致')
        api.call('/api/clips', demo('copper')[:-1], status=400)
        ensure(len(api.call('/api/library')['clips']) == 1, '无效源污染登记')
        return reused
    if name == 'interpret':
        other = api.setup('full')
        original = api.call('/api/interpretations/' + revision['id'])
        ensure(original == revision and other['id'] != revision['id'], '解释互相覆盖')
        return {'source': revision['source'], 'compare': other['source']}
    if name == 'compare':
        variants = [api.proof(revision, 'image', {'frame': 3, 'view': view})
                    for view in ('source', 'target')]
        ensure(len(set(variants)) == 2 and all(p[:4] == b'\x89PNG' for p in variants), '双联未区分')
        ensure(all(png_pixel(image, 30, 50) == (255, 255, 255) for image in variants), '同一亮斑未对齐')
        api.proof(revision, 'image', {'frame': 28, 'view': 'target'}, 400)
        return {'png_bytes': list(map(len, variants))}
    if name == 'diagnostic':
        graphic = api.proof(revision, 'image', {'frame': 3, 'view': 'mask'})
        reading = api.proof(revision, 'pick', {'frame': 3, 'x': 30, 'y': 50})
        ensure(reading['outside'][0] == 1 and reading['clipping'][0] == 1, '亮斑未被标记')
        ensure(png_pixel(graphic, 30, 50) == (247, 211, 60) and
               png_pixel(graphic, 0, 50) == (14, 20, 28), '掩膜优先级或坐标失效')
        api.proof(revision, 'image', {'frame': 28, 'view': 'mask'}, 400)
        return {'mask_bytes': len(graphic), 'source_code': reading['source']}
    if name == 'probe':
        p = api.proof(revision, 'pick', {'frame': 3, 'x': 30, 'y': 50})
        ensure(p['time'] == [1001, 8000] and p['source'] == [246, 128, 128]
               and p['target'] == [235, 128, 128], '源定位或目标码值不符合图卡')
        api.proof(revision, 'pick', {'frame': 3, 'x': 160, 'y': 50}, 400)
        return p
    if name == 'scope':
        report = api.proof(revision, 'scope', {'frame': 3, 'roi': [25, 48, 35, 63]})
        ensure(report['pixels'] == 150 and report['columns'] == 10
               and report['source'][0]['outside'] == 150
               and sum(v for _, _, v in report['source_wave']) == 150
               and report['target'][0]['max'] == 235, '选区统计不一致')
        api.proof(revision, 'scope', {'frame': 3, 'roi': [10, 10, 10, 15]}, 400)
        return {'area': report['pixels'], 'clipped': report['rgb_clipped']}
    if name == 'scan':
        report = api.proof(revision, 'scan', {'start': 0, 'stop': 5, 'roi': [28, 50, 31, 53]})
        counts = [v['flagged_pixels'] for v in report['rows']]
        ensure(counts == [0, 0, 9, 9, 3] and report['duration'] == [1001, 4800], '扫描越界随帧位置错误')
        api.proof(revision, 'scan', {'start': 6, 'stop': 6}, 400)
        return {'counts': counts, 'duration': report['duration']}
    if name in ('master', 'reopen', 'receipt'):
        record, data = api.export(revision)
        report = api.call('/api/receipts', data)
        ensure(report['receipt'] == record and report['frames'] == 4 and report['max'][0] == 235, '交接回读错误')
        if name == 'reopen':
            api.setup('full')
            ensure(record['id'] in api.call('/api/library')['masters'], '交接记录缺失')
            ensure(api.call(f"/api/masters/{record['id']}") == data, '交接随解释变动')
            api.call('/api/masters/' + '0' * 64, status=404)
        if name == 'receipt':
            _, source = unpack(data)
            clip = parse(source)
            y, cb, cr = clip.frame(0)
            frames = [(bytes([255]) + y[1:], cb, cr)] + [clip.frame(i) for i in range(1, 4)]
            video = y4m(clip.format, frames)
            unsigned = {k: v for k, v in record.items() if k != 'id'}
            tampered = keyed({**unsigned, 'video_sha256': digest(video),
                              'frame_sha256': [digest(b''.join(frame)) for frame in frames]})
            failure = api.call('/api/receipts', pack(tampered, video), status=400)
            ensure('量程外' in failure['error'], '重算摘要未发现实际越界')
        if name == 'master':
            again, payload = api.export(revision)
            ensure(again == record and data == payload, '重复导出不确定')
            api.proof(revision, 'master', {'start': 27, 'stop': 30}, 400)
        return {'count': report['frames'], 'receipt': record['id'][:12], 'max': report['max']}
    raise SystemExit('未知校样流程')


def run(name):
    with TemporaryDirectory(prefix='chromarail-') as root, StationServer(0, root) as server:
        with ThreadPoolExecutor(max_workers=1) as executor:
            job = executor.submit(server.serve_forever, .03)
            try:
                print(json.dumps(perform(Session(server.server_port), name), ensure_ascii=False))
            finally:
                server.shutdown()
                job.result()
