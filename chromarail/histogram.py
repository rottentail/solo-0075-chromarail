from collections import Counter


class Histogram:
    def __init__(self):
        self.channels = tuple(Counter() for _ in range(3))
        self.outside = [0, 0, 0]

    def add(self, values, directions):
        for i, value in enumerate(values):
            self.channels[i][value] += 1
            self.outside[i] += bool(directions[i])

    def result(self):
        return [{'min': min(c), 'max': max(c), 'outside': self.outside[i],
                 'bins': sorted(c.items())} for i, c in enumerate(self.channels)]
