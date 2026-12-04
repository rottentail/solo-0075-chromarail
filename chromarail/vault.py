from pathlib import Path
import re
from tempfile import NamedTemporaryFile

from .errors import Missing


class Vault:
    def __init__(self, root):
        self.root = Path(root)

    def path(self, namespace, identity, suffix):
        if not isinstance(identity, str) or not re.fullmatch(r'[0-9a-f]{64}', identity):
            raise Missing('记录编号无效')
        return self.root / namespace / (identity + suffix)

    def read(self, namespace, identity, suffix):
        path = self.path(namespace, identity, suffix)
        try:
            return path.read_bytes()
        except FileNotFoundError as exc:
            raise Missing('当前工位没有此记录') from exc

    def put(self, namespace, identity, suffix, data):
        path = self.path(namespace, identity, suffix)
        if path.exists():
            return
        path.parent.mkdir(parents=True, exist_ok=True)
        with NamedTemporaryFile(dir=path.parent, delete=False) as pending:
            staged = Path(pending.name)
            try:
                pending.write(data)
                pending.flush()
                staged.replace(path)
            finally:
                staged.unlink(missing_ok=True)

    def list(self, namespace, suffix):
        return sorted(p.stem for p in (self.root / namespace).glob(f'*{suffix}')
                      if re.fullmatch(r'[0-9a-f]{64}', p.stem))
