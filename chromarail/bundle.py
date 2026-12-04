import io
import zipfile

from .records import canonical

VIDEO = 'signal.y4m'
MANIFEST = 'receipt.json'
SCHEMA = 'chromarail-receipt-v1'


def pack(manifest, video):
    payload = io.BytesIO()
    with zipfile.ZipFile(payload, 'w') as archive:
        archive.writestr(zipfile.ZipInfo(MANIFEST), canonical(manifest), zipfile.ZIP_DEFLATED)
        archive.writestr(zipfile.ZipInfo(VIDEO), video, zipfile.ZIP_DEFLATED)
    return payload.getvalue()
