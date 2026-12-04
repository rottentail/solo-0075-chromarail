from functools import lru_cache

from . import master, receipt, revision
from .clip import parse
from .encoding import encoding
from .errors import Rejected
from .probe import probe
from .render import image
from .scope import measure
from .scan import scan
from .swatch import LABELS, demo
from .vault import Vault


class Workstation:
    def __init__(self, root):
        self.vault = Vault(root)
        self.clip = lru_cache(maxsize=2)(self.read_clip)
        self.demo = lru_cache(maxsize=len(LABELS))(self.load_demo)

    def ingest(self, data):
        clip = parse(data)
        self.vault.put('clips', clip.key, '.y4m', data)
        return clip.info()

    def read_clip(self, identity):
        return parse(self.vault.read('clips', identity, '.y4m'))

    def load_demo(self, name):
        if name not in LABELS:
            raise Rejected('找不到图卡')
        return self.ingest(demo(name))

    def create_revision(self, data):
        if not isinstance(data.get('clip'), str):
            raise Rejected('需要指定已登记的素材')
        return revision.create(self.vault, self.clip(data['clip']), data)

    def get_revision(self, identity):
        return revision.load(self.vault, identity)

    def execute(self, operation, identity, data):
        info = self.get_revision(identity)
        clip = self.clip(info['clip'])
        source, target = encoding(info['source']), encoding(info['target'])
        frame, roi = data.get('frame'), data.get('roi')
        if operation == 'image':
            return image(clip, frame, source, target, data.get('view'))
        if operation == 'scope':
            return measure(clip, frame, roi, source, target)
        if operation == 'pick':
            return probe(clip, frame, data.get('x'), data.get('y'), source, target)
        if operation == 'scan':
            return scan(clip, data.get('start'), data.get('stop'), roi, source, target)
        if operation == 'master':
            return master.materialize(self.vault, clip, info, data.get('start'), data.get('stop'))
        raise Rejected('未知校样操作')

    def download(self, identity):
        return self.vault.read('masters', identity, '.zip')

    def verify(self, data):
        return receipt.inspect(data)
