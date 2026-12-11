# Source: hdrh_1eeea9c

- Upstream: https://github.com/HdrHistogram/HdrHistogram_py (HdrHistogram/HdrHistogram_py)
- Fix commit: 1eeea9cc7250e9b9d6bc1b4fc07b8d188fd0adf3; parent: 1eeea9cc7250e9b9d6bc1b4fc07b8d188fd0adf3~1; commit date: 2026-10-12
- License: Apache-2.0 (upstream file LICENSE; see LICENSE)
- Upstream files used (parent version unless noted): hdrh/iterators.py, hdrh/histogram.py, test/test_hdrhistogram.py; the test file is taken at the fix commit, which adds the regression test(s)
- Trimmed / stubbed:
  - hdrh/iterators.py: dropped the module docstring (license and provenance text) and the classes AbstractLiLoIteratortype, LinearIterator, LogIterator and PercentileIterator; the remaining classes are byte-identical
  - hdrh/histogram.py: dropped the module docstring (license and provenance text); imports of PercentileIterator, LinearIterator and LogIterator removed
  - hdrh/histogram.py: HdrHistogram.__init__ lost its hdr_payload parameter (docstring entry, the 'if hdr_payload:' decode branch replaced by 'self.int_to_double_conversion_ratio = 1.0', and the argument to HdrHistogramEncoder)
  - hdrh/histogram.py: removed methods get_percentile_iterator, get_linear_iterator, get_log_iterator, encode, set_internal_tacking_values, get_counts_array_index, set_start_time_stamp, set_end_time_stamp, set_tag, get_tag, add, decode_and_add, decode, get_word_size, get_int_to_double_conversion_ratio, get_percentile_to_value_dict, output_percentile_distribution, dump, equals, and the commented-out adjust_internal_tacking_values block; all kept methods are byte-identical
  - Added hdrh/codec.py as a stub of upstream hdrh/codec.py (which is not included): HdrHistogramEncoder keeps only get_counts() and payload.counts_len, backed by a plain Python list; no encoding, base64, zlib, ctypes or C extension (word_size is accepted but counters are Python ints)
  - Added empty hdrh/__init__.py
  - Added pytest.ini that only registers the pytest marks 'basic' and 'iterators' used by the tests
  - Added empty conftest.py so that pytest puts repo/ on sys.path
  - tests/test_hdrhistogram.py: new file with imports reduced to struct, sys, pytest and HdrHistogram (the upstream file also imports pyhdrh, hdrh.log, hdrh.codec, hdrh.dump and ctypes); kept test_basic, test_iterators_include_final_counter (the fix commit's regression test), test_empty_histogram, test_large_numbers, test_record_value, test_highest_equivalent_value, test_scaled_highest_equiv_value, the percentile helpers and test_percentiles, test_recorded_iterator, test_reset_iterator, test_reset, test_invalid_significant_figures, test_out_of_range_values and test_mean_stddev; dropped the codec, log, pyhdrh and perf tests and the linear/log/percentile iterator tests
  - tests/test_hdrhistogram.py: removed 'assert histogram.equals(histogram)' from test_basic, the final three 'reset()' calls on the linear, log and percentile iterators from test_reset_iterator, and the print(...get_percentile_to_value_dict...) line from test_reset, because the code they call was dropped
  - tests/test_hdrhistogram.py: in test_iterators_include_final_counter removed the one-line docstring ('The final allocated counter contributes to iteration and statistics.') and the comment line '# Compute the expected quantized moments independently from the iterators.'
- solution.patch: Change the bound in AllValuesIterator.has_next to self.current_index < self.histogram.counts_len. solution.patch is code-line only (no docstring or comment changes).
