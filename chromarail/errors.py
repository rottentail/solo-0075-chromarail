class Rejected(ValueError):
    """Input was readable but violated a workstation contract."""


class Missing(LookupError):
    """A content address is absent from the local workspace."""


def integer(value, label):
    if type(value) is not int:
        raise Rejected(f'{label}需要整数')
    return value
