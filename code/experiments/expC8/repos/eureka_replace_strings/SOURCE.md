# eureka_replace_strings: source record

Real-repository code with an injected bug (SPEC_EXPC7 section 2.1); not a real bug.

- Repository: https://github.com/microsoft/eureka-ml-insights (microsoft/eureka-ml-insights)
- Licence: Apache-2.0 (upstream LICENSE copied to `LICENSE.upstream` in this folder)
- Stars: 187 (GitHub REST API, read 2026-11-27); not a fork, not archived, created 2024-07-18
- Pinned commit: a799da5dd91ad01cfd6248bb72f47bfa68e0e3cb (2026-11-16)
- API name (pool): `pandas.Series.str.replace(pat=dict)` (E18); F: apply several literal substring replacements
  from a mapping to a string column
- Function performing F upstream: `ReplaceStringsTransform.transform` in `eureka_ml_insights/data_utils/transform.py`
  (`for source, target in self.mapping.items(): df[column] = df[column].str.replace(source, target,
  case=self.case, regex=False)`)
- Upstream test that fails on the injected version:
  `tests/data_utils_tests/data_tests.py::TestDataTransform::test_replace_strings_transform`

## Upstream files used

- `eureka_ml_insights/__init__.py` (empty), `eureka_ml_insights/data_utils/__init__.py`,
  `eureka_ml_insights/data_utils/numeric_answer_utils.py`, `eureka_ml_insights/data_utils/encoders.py`,
  `eureka_ml_insights/data_utils/transform.py`
- tests: `tests/__init__.py`, `tests/data_utils_tests/__init__.py`, `tests/data_utils_tests/data_tests.py`

## Trims (deletions only; no line rewritten)

- **Deviation from rule 4 (trims are deletions only; recorded 2026-11-27 after the audit) -- addition:** `pytest.ini`
  with `[pytest]` / `python_files = *_tests.py` (upstream test modules are named `*_tests.py` and run with unittest
  discovery; pytest's default pattern would collect nothing). Configuration only: no test or source line is
  written or changed. The stage-8 grading scope (common8.in_scope8) treats `*_tests.py` modules as test files.
- `eureka_ml_insights/data_utils/transform.py`: removed `import tiktoken`, the imports of
  `eureka_ml_insights.configs.config.ModelConfig` and of the model classes from `eureka_ml_insights.models`
  (OpenAI / Azure / Anthropic / Gemini client stack, not in the image), and the two classes that use them,
  `TokenCounterTransform` (tiktoken) and `ExtractUsageTransform` (model classes).
- `eureka_ml_insights/data_utils/__init__.py`: removed the imports from `.data` (Azure / Hugging Face readers, PIL),
  `.prompt_processing` (jinja2) and `.spatial_utils`, the names `TokenCounterTransform` and `ExtractUsageTransform`
  from the `.transform` import, and the corresponding names from `__all__`.
- `tests/data_utils_tests/data_tests.py`: removed `from PIL import Image`, the imported names `HFDataReader`,
  `JinjaPromptTemplate`, `MMDataLoader`, `TokenCounterTransform`, the test classes `TestTokenCounterTransform`,
  `JinjaPromptTemplateTest`, `TestHFDataReader`, `TestMMDataLoader` (removed modules / data files), and two tests
  that fail upstream under pandas 3.1: `TestDataTransform.test_majorityvote_transform` (column order after
  groupby.apply) and the class `TestShuffleColumns`.
- Every other upstream file and directory (configs, core, metrics, models, user_configs, the other test modules
  and data) is left out.

## Injected change (upstream -> injected)

<!-- BEGIN injected diff (written by inject7; do not edit by hand) -->

```diff
--- a/eureka_ml_insights/data_utils/transform.py
+++ b/eureka_ml_insights/data_utils/transform.py
@@ -323,8 +323,7 @@
     def transform(self, df: pd.DataFrame) -> pd.DataFrame:
         self.validate(df)
         for column in self.columns:
-            for source, target in self.mapping.items():
-                df[column] = df[column].str.replace(source, target, case=self.case, regex=False)
+            df[column] = df[column].map(self.mapping)
 
         return df
 
```

<!-- END injected diff -->
