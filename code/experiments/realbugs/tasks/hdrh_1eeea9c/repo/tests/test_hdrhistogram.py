from __future__ import division
from __future__ import print_function
import struct
import sys

import pytest

from hdrh.histogram import HdrHistogram


def python_bitness():
    "cross-platform way of calculating bitness, returns either 32 or 64"
    return struct.calcsize("P") * 8


# histogram __init__ values
LOWEST = 1
HIGHEST = 3600 * 1000 * 1000
SIGNIFICANT = 3
TEST_VALUE_LEVEL = 4
INTERVAL = 10000
BITNESS = python_bitness()

@pytest.mark.basic
def test_basic():
    histogram = HdrHistogram(LOWEST, HIGHEST, SIGNIFICANT)
    expected_bucket_count = 22 if BITNESS == 64 else 21
    expected_counts_len = 23552 if BITNESS == 64 else 22528
    assert histogram.bucket_count == expected_bucket_count
    assert histogram.sub_bucket_count == 2048
    assert histogram.counts_len == expected_counts_len
    assert histogram.unit_magnitude == 0
    assert histogram.sub_bucket_half_count_magnitude == 10
    assert histogram.get_count_at_sub_bucket(0, 0) == 0

@pytest.mark.iterators
@pytest.mark.parametrize('lowest,highest,figures', [(1, 4095, 1), (8, 32767, 2)])
@pytest.mark.parametrize('word_size', [2, 4, 8])
def test_iterators_include_final_counter(lowest, highest, figures, word_size):
    histogram = HdrHistogram(lowest, highest, figures, word_size=word_size)
    last_value = histogram.get_value_from_index(histogram.counts_len - 1)
    assert last_value <= highest
    assert histogram.record_value(0)
    assert histogram.record_value(last_value, 3)

    recorded = [(item.value_iterated_to, item.count_added_in_this_iter_step)
                for item in histogram.get_recorded_iterator()]
    assert recorded == [(histogram.get_highest_equivalent_value(0), 1),
                        (histogram.get_highest_equivalent_value(last_value), 3)]
    all_values = [(item.value_iterated_to, item.count_at_value_iterated_to)
                  for item in histogram.get_all_values_iterator()]
    assert len(all_values) == histogram.counts_len
    assert all_values[-1] == (histogram.get_highest_equivalent_value(last_value), 3)

    zero_midpoint = (histogram.get_lowest_equivalent_value(0) +
                     histogram.get_highest_equivalent_value(0) + 1) // 2
    last_midpoint = (histogram.get_lowest_equivalent_value(last_value) +
                     histogram.get_highest_equivalent_value(last_value) + 1) // 2
    expected_mean = (zero_midpoint + 3 * last_midpoint) / 4
    expected_stddev = (((zero_midpoint - expected_mean) ** 2 +
                       3 * (last_midpoint - expected_mean) ** 2) / 4) ** 0.5
    assert histogram.get_mean_value() == expected_mean
    assert histogram.get_stddev() == pytest.approx(expected_stddev)

@pytest.mark.basic
def test_empty_histogram():
    histogram = HdrHistogram(LOWEST, HIGHEST, SIGNIFICANT)
    assert histogram.get_min_value() == 0
    assert histogram.get_max_value() == 0
    assert histogram.get_mean_value() == 0
    assert histogram.get_stddev() == 0

@pytest.mark.basic
def test_large_numbers():
    histogram = HdrHistogram(20000000, 100000000, 5)
    histogram.record_value(100000000)
    histogram.record_value(20000000)
    histogram.record_value(30000000)
    assert histogram.values_are_equivalent(20000000, histogram.get_value_at_percentile(50.0))
    assert histogram.values_are_equivalent(30000000, histogram.get_value_at_percentile(83.33))
    assert histogram.values_are_equivalent(100000000, histogram.get_value_at_percentile(83.34))
    assert histogram.values_are_equivalent(100000000, histogram.get_value_at_percentile(99.0))

@pytest.mark.basic
def test_record_value():
    histogram = HdrHistogram(LOWEST, HIGHEST, SIGNIFICANT)
    histogram.record_value(TEST_VALUE_LEVEL)
    assert histogram.get_count_at_value(TEST_VALUE_LEVEL) == 1
    assert histogram.get_total_count() == 1

@pytest.mark.basic
def test_highest_equivalent_value():
    histogram = HdrHistogram(LOWEST, HIGHEST, SIGNIFICANT)
    assert 8183 * 1024 + 1023 == histogram.get_highest_equivalent_value(8180 * 1024)
    assert 8191 * 1024 + 1023 == histogram.get_highest_equivalent_value(8191 * 1024)
    assert 8199 * 1024 + 1023 == histogram.get_highest_equivalent_value(8193 * 1024)
    assert 9999 * 1024 + 1023 == histogram.get_highest_equivalent_value(9995 * 1024)
    assert 10007 * 1024 + 1023 == histogram.get_highest_equivalent_value(10007 * 1024)
    assert 10015 * 1024 + 1023 == histogram.get_highest_equivalent_value(10008 * 1024)

@pytest.mark.basic
def test_scaled_highest_equiv_value():
    histogram = HdrHistogram(LOWEST, HIGHEST, SIGNIFICANT)
    assert histogram.get_highest_equivalent_value(8180) == 8183
    assert histogram.get_highest_equivalent_value(8191) == 8191
    assert histogram.get_highest_equivalent_value(8193) == 8199
    assert histogram.get_highest_equivalent_value(9995) == 9999
    assert histogram.get_highest_equivalent_value(10007) == 10007
    assert histogram.get_highest_equivalent_value(10008) == 10015

def load_histogram():
    histogram = HdrHistogram(LOWEST, HIGHEST, SIGNIFICANT)
    # record this value with a count of 10,000
    histogram.record_value(1000, 10000)
    histogram.record_value(100000000)
    return histogram

def load_corrected_histogram():
    histogram = HdrHistogram(LOWEST, HIGHEST, SIGNIFICANT)
    # record this value with a count of 10,000
    histogram.record_corrected_value(1000, INTERVAL, 10000)
    histogram.record_corrected_value(100000000, INTERVAL)
    return histogram

def check_percentile(hist, percentile, value, variation):
    value_at = hist.get_value_at_percentile(percentile)
    assert abs(value_at - value) < value * variation

def check_hist_percentiles(hist, total_count, perc_value_list):
    for pair in perc_value_list:
        check_percentile(hist, pair[0], pair[1], 0.001)
    assert hist.get_total_count() == total_count
    assert hist.values_are_equivalent(hist.get_min_value(), 1000.0)
    assert hist.values_are_equivalent(hist.get_max_value(), 100000000.0)

def check_percentiles(histogram, corrected_histogram):
    check_hist_percentiles(histogram,
                           10001,
                           ((30.0, 1000.0),
                            (99.0, 1000.0),
                            (99.99, 1000.0),
                            (99.999, 100000000.0),
                            (100.0, 100000000.0)))
    check_hist_percentiles(corrected_histogram,
                           20000,
                           ((30.0, 1000.0),
                            (50.0, 1000.0),
                            (75.0, 50000000.0),
                            (90.0, 80000000.0),
                            (99.0, 98000000.0),
                            (99.999, 100000000.0),
                            (100.0, 100000000.0)))

@pytest.mark.basic
def test_percentiles():
    check_percentiles(load_histogram(), load_corrected_histogram())

@pytest.mark.iterators
def test_recorded_iterator():
    hist = load_histogram()
    index = 0
    for item in hist.get_recorded_iterator():
        count_added_in_this_bucket = item.count_added_in_this_iter_step
        if index == 0:
            assert count_added_in_this_bucket == 10000
        else:
            assert count_added_in_this_bucket == 1
        index += 1
    assert index == 2

    hist = load_corrected_histogram()
    index = 0
    total_added_count = 0
    for item in hist.get_recorded_iterator():
        count_added_in_this_bucket = item.count_added_in_this_iter_step
        if index == 0:
            assert count_added_in_this_bucket == 10000

        assert item.count_at_value_iterated_to != 0
        total_added_count += count_added_in_this_bucket
        index += 1
    assert total_added_count == 20000
    assert total_added_count == hist.get_total_count()

@pytest.mark.iterators
def test_reset_iterator():
    hist = load_corrected_histogram()
    itr = hist.get_recorded_iterator()

    # do a partial iteration
    index = 0
    total_added_count = 0
    for item in itr:
        count_added_in_this_bucket = item.count_added_in_this_iter_step
        if index == 0:
            assert count_added_in_this_bucket == 10000

        assert item.count_at_value_iterated_to != 0
        total_added_count += count_added_in_this_bucket
        index += 1
        if total_added_count >= 10000:
            break

    # reset iterator and do a full iteration
    itr.reset()
    index = 0
    total_added_count = 0
    for item in itr:
        count_added_in_this_bucket = item.count_added_in_this_iter_step
        if index == 0:
            assert count_added_in_this_bucket == 10000

        assert item.count_at_value_iterated_to != 0
        total_added_count += count_added_in_this_bucket
        index += 1
    assert total_added_count == 20000
    assert total_added_count == hist.get_total_count()

    # just run the reset method
    hist.get_all_values_iterator().reset()

@pytest.mark.basic
def test_reset():
    histogram = load_histogram()
    histogram.reset()
    assert histogram.get_total_count() == 0
    assert histogram.get_value_at_percentile(99.99) == 0
    assert histogram.get_start_time_stamp() == sys.maxsize
    assert histogram.get_end_time_stamp() == 0

@pytest.mark.basic
def test_invalid_significant_figures():
    try:
        HdrHistogram(LOWEST, HIGHEST, -1)
        assert False
    except ValueError:
        pass
    try:
        HdrHistogram(LOWEST, HIGHEST, 6)
        assert False
    except ValueError:
        pass

@pytest.mark.basic
def test_out_of_range_values():
    histogram = HdrHistogram(1, 1000, 4)
    assert histogram.record_value(32767)
    assert histogram.record_value(32768) is False


# Make up a list of values for testing purpose
VALUES_LIST = (
    1000,
    1000,
    3000,
    3000
)

@pytest.mark.basic
def test_mean_stddev():
    # fill up a histogram with the values in the list
    histogram = HdrHistogram(LOWEST, HIGHEST, SIGNIFICANT)
    for value in VALUES_LIST:
        histogram.record_value(value)
    assert histogram.get_mean_value() == 2000.5
    assert histogram.get_stddev() == 1000.5

