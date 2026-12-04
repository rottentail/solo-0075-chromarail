import json

from .encoding import encoding
from .records import canonical, keyed


def create(vault, clip, data):
    source, target = encoding(data.get('source')), encoding(data.get('target'))
    record = keyed({'clip': clip.key, 'source': source.data(), 'target': target.data()})
    vault.put('interpretations', record['id'], '.json', canonical(record))
    return record


def load(vault, identity):
    return json.loads(vault.read('interpretations', identity, '.json'))
