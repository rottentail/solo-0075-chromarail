import json
from hashlib import sha256


def canonical(data):
    return json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode('utf-8')


def digest(data):
    return sha256(data).hexdigest()


def keyed(data):
    return {**data, 'id': digest(canonical(data))}
