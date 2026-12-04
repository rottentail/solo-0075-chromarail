from collections import Counter


class Waveform:
    def __init__(self, width):
        self.width = width
        self.columns = min(width, 80)
        self.buckets = Counter()

    def add(self, x, value):
        self.buckets[x * self.columns // self.width, value] += 1

    def points(self):
        return [(x, y, count) for (x, y), count in sorted(self.buckets.items())]
