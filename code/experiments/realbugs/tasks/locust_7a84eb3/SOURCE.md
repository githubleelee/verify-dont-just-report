# Source: locust_7a84eb3

- Upstream: https://github.com/locustio/locust (locustio/locust)
- Fix commit: 7a84eb3adfa33311efcb0de86e5a69409a973959; parent: 7a84eb3adfa33311efcb0de86e5a69409a973959~1; commit date: 2026-07-21
- License: MIT (upstream file LICENSE; see LICENSE)
- Upstream files used (parent version unless noted): locust/stats.py, locust/test/test_stats.py; the test file is taken at the fix commit, which adds the regression test(s)
- Trimmed / stubbed:
  - locust/stats.py: new file assembled from byte-identical pieces of the parent: CURRENT_RESPONSE_TIME_PERCENTILE_WINDOW (with its docstring), CachedResponseTimes, bucket_response_time, calculate_response_time_percentile, diff_response_time_dicts, a trimmed StatsEntry (__init__, reset, log, _log_time_of_request, _log_response_time, log_error, avg_response_time, median_response_time, get_response_time_percentile, _cache_response_times) and median_from_dict; imports reduced to time, OrderedDict, defaultdict, namedtuple and copy
  - Dropped from locust/stats.py: gevent, the web/CSV/history code, RequestStats, EntriesDict, StatsError, the other StatsEntry methods (rps, extend, serialize, to_string, percentile and so on), and get_current_response_time_percentile; proper_round, which only the dropped to_dict used, is not needed
  - Rewrote locust/__init__.py as an empty file
  - tests/test_stats.py: new file with imports reduced to time, unittest and the names from locust.stats; TestRequestStats.setUp rewritten (no RequestStats): self.stats = None, self.s = StatsEntry(None, 'test_entry', 'GET') and the same nine log() calls (45, 135, 44, None, 375, 601, 35, 79, None); TestStatsEntryResponseTimesCache.setUp sets self.stats = None
  - tests/test_stats.py: kept test_percentile, test_percentile_with_none_response_times (the regression test, byte-identical, no comments), test_median, test_median_out_of_min_max_bounds, test_avg, test_total_content_length, test_avg_only_none, test_reset_min_response_time, the cache tests test_response_times_cached, test_response_times_not_cached_if_not_enabled, test_latest_total_response_times_pruned, test_diff_response_times_dicts, and TestBucketResponseTime.test_default_bucketing; all other tests need gevent, the web UI, RequestStats or code that was dropped
  - Added empty conftest.py so that pytest puts repo/ on sys.path
- solution.patch: Pass self.num_requests - self.num_none_requests as the denominator, as avg_response_time and median_response_time already do. solution.patch includes the two upstream explanatory comment lines added by the fix.
