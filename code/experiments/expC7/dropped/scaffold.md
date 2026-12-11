# Dropped candidates: scaffold builder (append-only; one line per candidate; format in TASK_GUIDE.md section 6)

- 2026-11-25 | fnmatch.filterfalse | ai-christianson/RA.Aid@e71bb83 | ra_aid/file_listing.py::get_all_project_files | rule 3 | no upstream test passes exclude_patterns, so no own test fails when the exclusion is not performed
- 2026-11-25 | heapq.heappop_max | webrecorder/pywb@28750e6 | pywb/warcserver/index/cdxops.py::cdx_sort_closest | rule 4 | the function itself calls warcio.timeutils (not in the image), so it cannot be trimmed to run in the sandbox
- 2026-11-25 | numpy.sort(descending=) | Arize-ai/phoenix@? | src/phoenix/metrics/retrieval_metrics.py:68 | rule 2 | Elastic License 2.0 is not OSI-approved
