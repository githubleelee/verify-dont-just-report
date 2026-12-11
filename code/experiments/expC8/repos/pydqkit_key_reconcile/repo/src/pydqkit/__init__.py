# SPDX-FileCopyrightText: 2026-present Niki Zheng <xn689819@dal.ca>
#
# SPDX-License-Identifier: MIT
from .profiling import profile_dataframe, profile_csv
from .viz import profile_to_html, profile_csv_to_html
from .__about__ import __version__
from .etl_validation import compare_datasets


__all__ = [
    "profile_dataframe",
    "profile_csv",
    "profile_to_html",
    "profile_csv_to_html",
    "compare_datasets",
    "__version__",
]