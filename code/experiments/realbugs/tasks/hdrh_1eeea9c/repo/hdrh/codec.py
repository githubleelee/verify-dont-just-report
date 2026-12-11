class _Payload(object):
    def __init__(self, counts_len):
        self.counts_len = counts_len

class HdrHistogramEncoder(object):
    def __init__(self, histogram, b64_wrap):
        self.payload = _Payload(histogram.counts_len)
        self.counts = [0] * histogram.counts_len

    def get_counts(self):
        return self.counts
