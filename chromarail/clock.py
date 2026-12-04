from fractions import Fraction


def timestamp(frame, rate):
    value = Fraction(frame, 1) / rate
    return {'frame': frame, 'time': [value.numerator, value.denominator],
            'seconds': float(value)}


def duration(start, stop, rate):
    value = Fraction(stop - start, 1) / rate
    return [value.numerator, value.denominator]
