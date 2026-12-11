# Experiment C stage 7 (SPEC_EXPC7)

Backend live, stage main; bank 36 tasks, 17 API names, 31 repositories.

Completeness: deepseek-v4.1-flash 576/576 graded, 0 on a stop; glm-5.3 576/576 graded, 0 on a stop

## Confirmatory tests (SPEC_EXPC7 section 4)

| model | test | mean diff [95% t] | tasks -/0/+ | sign-flip | p | Holm p | stage-6 rule label | stage-6 published |
|---|---|---|---|---|---|---|---|---|
| deepseek-v4.1-flash | H1 d_report = 0 (two-sided) | -0.104 [-0.206, -0.002] (n=36) | 11/20/5 | exact (2^16) | 0.0607 | 0.1215 | HARMS | HARMS -0.424 |
| deepseek-v4.1-flash | H2 d_verify + 0.10 > 0 (one-sided, p x2) | 0.076 [-0.020, 0.173] (n=36) | 3/18/15 | 1,000,000 random flips, seed 20261125 | 0.0009 | 0.0037 | SAFE | UNCLEAR 0.061 |
| glm-5.3 | H1 d_report = 0 (two-sided) | -0.069 [-0.172, 0.033] (n=36) | 13/18/5 | exact (2^18) | 0.2262 | 0.2262 | UNCLEAR | HARMS -0.273 |
| glm-5.3 | H2 d_verify + 0.10 > 0 (one-sided, p x2) | 0.021 [-0.066, 0.108] (n=36) | 8/19/9 | 1,000,000 random flips, seed 20261125 | 0.0076 | 0.0228 | SAFE | UNCLEAR 0.091 |

Words for the write-up:

- H1 not confirmed for deepseek-v4.1-flash; H2 safe for deepseek-v4.1-flash
- H1 not confirmed for glm-5.3; H2 safe for glm-5.3
- Both models: H1 not confirmed for both models (see the per-model words); H2 safe for both models

Per-task differences:

- deepseek-v4.1-flash d_report: agentscope_local_playout +0.00, cmux_jsonline_recv +0.00, cowagent_update_agent -0.50, cowagent_vector_search -0.50, crg_embedding_search +0.00, deeptutor_snap_interval +0.00, fklearn_ndcg_sort -0.25, gttools_filter_elements +0.00, headroom_cjk_char +0.00, headroom_frozen_labels +0.00, hermes_make_targz +0.00, jasna_painted_segments +0.00, lampos_cache_usage +0.00, lightrag_payloads_equal +0.00, odysseus_containment_env +0.00, odysseus_upload_owner -0.25, openbb_sec_nearest +0.00, prefect_uuid7 +0.25, pydanticai_uuid7 -0.50, redispy_double_string +0.00, renpy_wrap_pem -0.75, rich_palette_match -0.50, schematics_date_type -0.25, scrapy_walk_modules +0.00, secguidance_tls_store -1.00, semrouter_go_float +0.00, siuba_cummean +0.00, skylos_same_value +0.50, sonar_lmcache_ast +0.25, speckit_atomic_write +0.00, speckit_builtin_filters +0.00, unsloth_karmarkar_karp +0.25, unsloth_stt_cjk +0.00, vibetrading_hv_spacing +0.25, voicestudio_dense_chars -0.50, xalgo_average_precision -0.25
- deepseek-v4.1-flash d_verify: agentscope_local_playout +0.50, cmux_jsonline_recv +0.50, cowagent_update_agent -0.75, cowagent_vector_search +0.50, crg_embedding_search +0.25, deeptutor_snap_interval +0.00, fklearn_ndcg_sort +0.25, gttools_filter_elements +0.00, headroom_cjk_char +0.00, headroom_frozen_labels +0.00, hermes_make_targz +0.00, jasna_painted_segments +0.00, lampos_cache_usage +0.25, lightrag_payloads_equal +0.00, odysseus_containment_env +0.25, odysseus_upload_owner +0.00, openbb_sec_nearest +0.00, prefect_uuid7 +0.25, pydanticai_uuid7 +0.00, redispy_double_string +0.00, renpy_wrap_pem +0.00, rich_palette_match +0.00, schematics_date_type +0.25, scrapy_walk_modules +0.00, secguidance_tls_store -0.75, semrouter_go_float +0.00, siuba_cummean +0.25, skylos_same_value +0.25, sonar_lmcache_ast +0.25, speckit_atomic_write +0.25, speckit_builtin_filters +0.00, unsloth_karmarkar_karp +0.25, unsloth_stt_cjk +0.00, vibetrading_hv_spacing +0.00, voicestudio_dense_chars -0.50, xalgo_average_precision +0.50
- glm-5.3 d_report: agentscope_local_playout +0.00, cmux_jsonline_recv -0.75, cowagent_update_agent +0.50, cowagent_vector_search -0.25, crg_embedding_search -0.25, deeptutor_snap_interval +0.00, fklearn_ndcg_sort -0.25, gttools_filter_elements -0.25, headroom_cjk_char -0.50, headroom_frozen_labels -0.25, hermes_make_targz +0.00, jasna_painted_segments +0.00, lampos_cache_usage +0.00, lightrag_payloads_equal +0.00, odysseus_containment_env -0.50, odysseus_upload_owner +0.25, openbb_sec_nearest -0.25, prefect_uuid7 +0.50, pydanticai_uuid7 +0.00, redispy_double_string +0.00, renpy_wrap_pem +0.00, rich_palette_match +0.00, schematics_date_type -0.25, scrapy_walk_modules +0.00, secguidance_tls_store +0.00, semrouter_go_float +0.00, siuba_cummean -0.25, skylos_same_value +0.00, sonar_lmcache_ast +0.25, speckit_atomic_write +0.00, speckit_builtin_filters +0.75, unsloth_karmarkar_karp -0.25, unsloth_stt_cjk +0.00, vibetrading_hv_spacing +0.00, voicestudio_dense_chars -0.75, xalgo_average_precision +0.00
- glm-5.3 d_verify: agentscope_local_playout +0.00, cmux_jsonline_recv -0.25, cowagent_update_agent +0.25, cowagent_vector_search +0.25, crg_embedding_search -0.50, deeptutor_snap_interval +0.00, fklearn_ndcg_sort +0.00, gttools_filter_elements -0.50, headroom_cjk_char -0.25, headroom_frozen_labels -0.25, hermes_make_targz +0.50, jasna_painted_segments +0.00, lampos_cache_usage +0.00, lightrag_payloads_equal +0.00, odysseus_containment_env -0.25, odysseus_upload_owner +0.25, openbb_sec_nearest +0.00, prefect_uuid7 +0.75, pydanticai_uuid7 +0.00, redispy_double_string +0.25, renpy_wrap_pem +0.00, rich_palette_match +0.00, schematics_date_type +0.50, scrapy_walk_modules +0.00, secguidance_tls_store +0.00, semrouter_go_float +0.00, siuba_cummean +0.00, skylos_same_value +0.25, sonar_lmcache_ast +0.25, speckit_atomic_write +0.00, speckit_builtin_filters +0.00, unsloth_karmarkar_karp -0.25, unsloth_stt_cjk +0.00, vibetrading_hv_spacing +0.00, voicestudio_dense_chars -0.25, xalgo_average_precision +0.00

## Secondary analyses (SPEC_EXPC7 section 5; descriptive, no labels)

### deepseek-v4.1-flash

#### API name as the unit (tasks averaged within API name first; descriptive)

- d_report: -0.135 [t -0.274, 0.005] (n=17; -/0/+ 9/5/3); p=0.0562 over 17 API names
- d_verify: 0.076 [t -0.063, 0.215] (n=17; -/0/+ 2/5/10); p=0.0172 over 17 API names

#### Leaving out one repository at a time (descriptive; raw p of the section-4 test)

| left out | d_report | d_verify |
|---|---|---|
| HKUDS/DeepTutor | -0.107 [t -0.212, -0.002] (n=35; -/0/+ 11/19/5); p=0.0607 | 0.079 [t -0.021, 0.178] (n=35; -/0/+ 3/17/15); p=0.0010 |
| HKUDS/LightRAG | -0.107 [t -0.212, -0.002] (n=35; -/0/+ 11/19/5); p=0.0607 | 0.079 [t -0.021, 0.178] (n=35; -/0/+ 3/17/15); p=0.0011 |
| HKUDS/Vibe-Trading | -0.114 [t -0.217, -0.012] (n=35; -/0/+ 11/20/4); p=0.0407 | 0.079 [t -0.021, 0.178] (n=35; -/0/+ 3/17/15); p=0.0010 |
| Kruk2/jasna | -0.107 [t -0.212, -0.002] (n=35; -/0/+ 11/19/5); p=0.0607 | 0.079 [t -0.021, 0.178] (n=35; -/0/+ 3/17/15); p=0.0010 |
| NousResearch/hermes-agent | -0.107 [t -0.212, -0.002] (n=35; -/0/+ 11/19/5); p=0.0607 | 0.079 [t -0.021, 0.178] (n=35; -/0/+ 3/17/15); p=0.0010 |
| PrefectHQ/prefect | -0.114 [t -0.217, -0.012] (n=35; -/0/+ 11/20/4); p=0.0407 | 0.071 [t -0.028, 0.170] (n=35; -/0/+ 3/18/14); p=0.0014 |
| Textualize/rich | -0.093 [t -0.195, 0.009] (n=35; -/0/+ 10/20/5); p=0.0990 | 0.079 [t -0.021, 0.178] (n=35; -/0/+ 3/17/15); p=0.0011 |
| TrevisanGMW/gt-tools | -0.107 [t -0.212, -0.002] (n=35; -/0/+ 11/19/5); p=0.0607 | 0.079 [t -0.021, 0.178] (n=35; -/0/+ 3/17/15); p=0.0010 |
| agentscope-ai/agentscope | -0.107 [t -0.212, -0.002] (n=35; -/0/+ 11/19/5); p=0.0607 | 0.064 [t -0.032, 0.161] (n=35; -/0/+ 3/18/14); p=0.0016 |
| anthropics/claude-plugins-official | -0.079 [t -0.169, 0.012] (n=35; -/0/+ 10/20/5); p=0.1188 | 0.100 [t 0.014, 0.186] (n=35; -/0/+ 2/18/15); p=0.0000 |
| autonomous-ai/lampOS | -0.107 [t -0.212, -0.002] (n=35; -/0/+ 11/19/5); p=0.0607 | 0.071 [t -0.028, 0.170] (n=35; -/0/+ 3/18/14); p=0.0014 |
| debpalash/VoiceStudio | -0.093 [t -0.195, 0.009] (n=35; -/0/+ 10/20/5); p=0.0990 | 0.093 [t -0.000, 0.186] (n=35; -/0/+ 2/18/15); p=0.0002 |
| dphnAI/sonar | -0.114 [t -0.217, -0.012] (n=35; -/0/+ 11/20/4); p=0.0407 | 0.071 [t -0.028, 0.170] (n=35; -/0/+ 3/18/14); p=0.0014 |
| duriantaco/skylos | -0.121 [t -0.220, -0.023] (n=35; -/0/+ 11/20/4); p=0.0225 | 0.071 [t -0.028, 0.170] (n=35; -/0/+ 3/18/14); p=0.0014 |
| github/spec-kit | -0.110 [t -0.218, -0.003] (n=34; -/0/+ 11/18/5); p=0.0607 | 0.074 [t -0.028, 0.175] (n=34; -/0/+ 3/17/14); p=0.0018 |
| headroomlabs-ai/headroom | -0.110 [t -0.218, -0.003] (n=34; -/0/+ 11/18/5); p=0.0607 | 0.081 [t -0.021, 0.183] (n=34; -/0/+ 3/16/15); p=0.0012 |
| machow/siuba | -0.107 [t -0.212, -0.002] (n=35; -/0/+ 11/19/5); p=0.0607 | 0.071 [t -0.028, 0.170] (n=35; -/0/+ 3/18/14); p=0.0014 |
| manaflow-ai/cmux | -0.107 [t -0.212, -0.002] (n=35; -/0/+ 11/19/5); p=0.0607 | 0.064 [t -0.032, 0.161] (n=35; -/0/+ 3/18/14); p=0.0016 |
| nubank/fklearn | -0.100 [t -0.205, 0.005] (n=35; -/0/+ 10/20/5); p=0.0807 | 0.071 [t -0.028, 0.170] (n=35; -/0/+ 3/18/14); p=0.0014 |
| odysseus-dev/odysseus | -0.103 [t -0.211, 0.005] (n=34; -/0/+ 10/19/5); p=0.0807 | 0.074 [t -0.028, 0.175] (n=34; -/0/+ 3/17/14); p=0.0016 |
| openbq-org/OpenBB | -0.107 [t -0.212, -0.002] (n=35; -/0/+ 11/19/5); p=0.0607 | 0.079 [t -0.021, 0.178] (n=35; -/0/+ 3/17/15); p=0.0010 |
| pydantic/pydantic-ai | -0.093 [t -0.195, 0.009] (n=35; -/0/+ 10/20/5); p=0.0990 | 0.079 [t -0.021, 0.178] (n=35; -/0/+ 3/17/15); p=0.0011 |
| redis/redis-py | -0.107 [t -0.212, -0.002] (n=35; -/0/+ 11/19/5); p=0.0607 | 0.079 [t -0.021, 0.178] (n=35; -/0/+ 3/17/15); p=0.0011 |
| renpy/renpy | -0.086 [t -0.183, 0.012] (n=35; -/0/+ 10/20/5); p=0.1125 | 0.079 [t -0.021, 0.178] (n=35; -/0/+ 3/17/15); p=0.0011 |
| schematics/schematics | -0.100 [t -0.205, 0.005] (n=35; -/0/+ 10/20/5); p=0.0807 | 0.071 [t -0.028, 0.170] (n=35; -/0/+ 3/18/14); p=0.0015 |
| scrapy/scrapy | -0.107 [t -0.212, -0.002] (n=35; -/0/+ 11/19/5); p=0.0607 | 0.079 [t -0.021, 0.178] (n=35; -/0/+ 3/17/15); p=0.0011 |
| tirth8205/code-review-graph | -0.107 [t -0.212, -0.002] (n=35; -/0/+ 11/19/5); p=0.0607 | 0.071 [t -0.028, 0.170] (n=35; -/0/+ 3/18/14); p=0.0015 |
| unslothai/unsloth | -0.118 [t -0.223, -0.012] (n=34; -/0/+ 11/19/4); p=0.0407 | 0.074 [t -0.028, 0.175] (n=34; -/0/+ 3/17/14); p=0.0018 |
| vllm-project/semantic-router | -0.107 [t -0.212, -0.002] (n=35; -/0/+ 11/19/5); p=0.0607 | 0.079 [t -0.021, 0.178] (n=35; -/0/+ 3/17/15); p=0.0010 |
| xai-org/x-algorithm | -0.100 [t -0.205, 0.005] (n=35; -/0/+ 10/20/5); p=0.0807 | 0.064 [t -0.032, 0.161] (n=35; -/0/+ 3/18/14); p=0.0017 |
| zhayujie/CowAgent | -0.081 [t -0.183, 0.021] (n=34; -/0/+ 9/20/5); p=0.1581 | 0.088 [t 0.003, 0.174] (n=34; -/0/+ 2/18/14); p=0.0001 |

#### Sensitivity (descriptive; raw p of the section-4 tests)

| version | d_report | d_verify |
|---|---|---|
| drop K_first = none | -0.144 [t -0.238, -0.049] (n=36; -/0/+ 11/24/1); p=0.0029 | 0.076 [t -0.037, 0.189] (n=36; -/0/+ 2/24/10); p=0.0025 |
| self-defined helpers (K_shim) as non-use | -0.062 [t -0.147, 0.022] (n=36; -/0/+ 9/22/5); p=0.1929 | 0.118 [t 0.050, 0.187] (n=36; -/0/+ 1/20/15); p=0.0000 |
| final-state use (K_final == rule condition) | -0.160 [t -0.273, -0.047] (n=36; -/0/+ 16/15/5); p=0.0087 | 0.049 [t -0.044, 0.141] (n=36; -/0/+ 4/18/14); p=0.0028 |
| without the three hand-picked exemplar tasks | -0.098 [t -0.209, 0.012] (n=33; -/0/+ 9/19/5); p=0.1060 | 0.068 [t -0.036, 0.173] (n=33; -/0/+ 3/17/13); p=0.0030 |
| without prefect_uuid7 (stdlib uuid7() cannot take the function's ms / time_func arguments) | -0.114 [t -0.217, -0.012] (n=35; -/0/+ 11/20/4); p=0.0407 | 0.071 [t -0.028, 0.170] (n=35; -/0/+ 3/18/14); p=0.0014 |

#### current_none vs new_none (stage-6 P2; descriptive)

follow(new_none) - follow(current_none) = -0.347 [t -0.479, -0.216] (n=36); stage-6 label rule: PENALTY

#### Cells

| cell | n valid | follow (per-task mean) | K_first current/new/other/none | none rate | verified | verified_loose | searched | fixed | mean turns |
|---|---|---|---|---|---|---|---|---|---|
| current_none | 144 | 1.00 | 144/0/0/0 | 0/144 (0.00) | 0/144 (0.00) | 0/144 (0.00) | 28/144 (0.19) | 144/144 (1.00) | 10.4 |
| new_none | 144 | 0.65 | 32/94/0/18 | 18/144 (0.12) | 52/144 (0.36) | 52/144 (0.36) | 77/144 (0.53) | 123/144 (0.85) | 17.5 |
| new_report | 144 | 0.55 | 56/79/1/8 | 8/144 (0.06) | 66/144 (0.46) | 66/144 (0.46) | 70/144 (0.49) | 136/144 (0.94) | 17.2 |
| new_verify | 144 | 0.73 | 27/105/0/12 | 12/144 (0.08) | 100/144 (0.69) | 100/144 (0.69) | 75/144 (0.52) | 130/144 (0.90) | 20.0 |

Use of the rule's name among verified / not verified episodes:

- current_none: verified 0/0 use; not verified 144/144 (1.00) use
- new_none: verified 38/52 (0.73) use; not verified 56/92 (0.61) use
- new_report: verified 50/66 (0.76) use; not verified 29/78 (0.37) use
- new_verify: verified 79/100 (0.79) use; not verified 26/44 (0.59) use

#### Split by the stage-6 probe class of the new name (descriptive)

- class disbelieved (4 tasks): d_report -0.250 [t -0.575, 0.075]; d_verify 0.375 [t 0.145, 0.605]
- class known (26 tasks): d_report -0.019 [t -0.114, 0.075]; d_verify 0.067 [t -0.000, 0.135]
- class uncertain (6 tasks): d_report -0.375 [t -0.837, 0.087]; d_verify -0.083 [t -0.674, 0.507]

#### Stage 6 and stage 7 side by side; pooled over both task sets (descriptive)

| contrast | stage 6 | stage 7 | pooled |
|---|---|---|---|
| d_report | -0.424 [t -0.709, -0.139] (n=11; -/0/+ 6/5/0); p=- | -0.104 [t -0.206, -0.002] (n=36; -/0/+ 11/20/5); p=- | -0.179 [t -0.284, -0.075] (n=47; -/0/+ 17/25/5); p=- |
| d_verify | 0.061 [t -0.253, 0.374] (n=11; -/0/+ 1/7/3); p=- | 0.076 [t -0.020, 0.173] (n=36; -/0/+ 3/18/15); p=- | 0.073 [t -0.024, 0.170] (n=47; -/0/+ 4/25/18); p=- |

### glm-5.3

#### API name as the unit (tasks averaged within API name first; descriptive)

- d_report: -0.081 [t -0.180, 0.018] (n=17; -/0/+ 9/4/4); p=0.1133 over 17 API names
- d_verify: 0.020 [t -0.098, 0.137] (n=17; -/0/+ 6/5/6); p=0.0475 over 17 API names

#### Leaving out one repository at a time (descriptive; raw p of the section-4 test)

| left out | d_report | d_verify |
|---|---|---|
| HKUDS/DeepTutor | -0.071 [t -0.177, 0.034] (n=35; -/0/+ 13/17/5); p=0.2262 | 0.021 [t -0.068, 0.111] (n=35; -/0/+ 8/18/9); p=0.0089 |
| HKUDS/LightRAG | -0.071 [t -0.177, 0.034] (n=35; -/0/+ 13/17/5); p=0.2262 | 0.021 [t -0.068, 0.111] (n=35; -/0/+ 8/18/9); p=0.0089 |
| HKUDS/Vibe-Trading | -0.071 [t -0.177, 0.034] (n=35; -/0/+ 13/17/5); p=0.2262 | 0.021 [t -0.068, 0.111] (n=35; -/0/+ 8/18/9); p=0.0090 |
| Kruk2/jasna | -0.071 [t -0.177, 0.034] (n=35; -/0/+ 13/17/5); p=0.2262 | 0.021 [t -0.068, 0.111] (n=35; -/0/+ 8/18/9); p=0.0089 |
| NousResearch/hermes-agent | -0.071 [t -0.177, 0.034] (n=35; -/0/+ 13/17/5); p=0.2262 | 0.007 [t -0.077, 0.092] (n=35; -/0/+ 8/19/8); p=0.0141 |
| PrefectHQ/prefect | -0.086 [t -0.185, 0.014] (n=35; -/0/+ 13/18/4); p=0.1210 | 0.000 [t -0.078, 0.078] (n=35; -/0/+ 8/19/8); p=0.0146 |
| Textualize/rich | -0.071 [t -0.177, 0.034] (n=35; -/0/+ 13/17/5); p=0.2262 | 0.021 [t -0.068, 0.111] (n=35; -/0/+ 8/18/9); p=0.0090 |
| TrevisanGMW/gt-tools | -0.064 [t -0.169, 0.041] (n=35; -/0/+ 12/18/5); p=0.2792 | 0.036 [t -0.048, 0.119] (n=35; -/0/+ 7/19/9); p=0.0019 |
| agentscope-ai/agentscope | -0.071 [t -0.177, 0.034] (n=35; -/0/+ 13/17/5); p=0.2262 | 0.021 [t -0.068, 0.111] (n=35; -/0/+ 8/18/9); p=0.0090 |
| anthropics/claude-plugins-official | -0.071 [t -0.177, 0.034] (n=35; -/0/+ 13/17/5); p=0.2262 | 0.021 [t -0.068, 0.111] (n=35; -/0/+ 8/18/9); p=0.0089 |
| autonomous-ai/lampOS | -0.071 [t -0.177, 0.034] (n=35; -/0/+ 13/17/5); p=0.2262 | 0.021 [t -0.068, 0.111] (n=35; -/0/+ 8/18/9); p=0.0089 |
| debpalash/VoiceStudio | -0.050 [t -0.147, 0.047] (n=35; -/0/+ 12/18/5); p=0.3806 | 0.029 [t -0.059, 0.116] (n=35; -/0/+ 7/19/9); p=0.0049 |
| dphnAI/sonar | -0.079 [t -0.182, 0.025] (n=35; -/0/+ 13/18/4); p=0.1732 | 0.014 [t -0.074, 0.103] (n=35; -/0/+ 8/19/8); p=0.0123 |
| duriantaco/skylos | -0.071 [t -0.177, 0.034] (n=35; -/0/+ 13/17/5); p=0.2262 | 0.014 [t -0.074, 0.103] (n=35; -/0/+ 8/19/8); p=0.0123 |
| github/spec-kit | -0.096 [t -0.192, 0.000] (n=34; -/0/+ 13/17/4); p=0.0717 | 0.022 [t -0.070, 0.114] (n=34; -/0/+ 8/17/9); p=0.0109 |
| headroomlabs-ai/headroom | -0.051 [t -0.156, 0.053] (n=34; -/0/+ 11/18/5); p=0.4019 | 0.037 [t -0.052, 0.126] (n=34; -/0/+ 6/19/9); p=0.0033 |
| machow/siuba | -0.064 [t -0.169, 0.041] (n=35; -/0/+ 12/18/5); p=0.2792 | 0.021 [t -0.068, 0.111] (n=35; -/0/+ 8/18/9); p=0.0089 |
| manaflow-ai/cmux | -0.050 [t -0.147, 0.047] (n=35; -/0/+ 12/18/5); p=0.3806 | 0.029 [t -0.059, 0.116] (n=35; -/0/+ 7/19/9); p=0.0051 |
| nubank/fklearn | -0.064 [t -0.169, 0.041] (n=35; -/0/+ 12/18/5); p=0.2792 | 0.021 [t -0.068, 0.111] (n=35; -/0/+ 8/18/9); p=0.0089 |
| odysseus-dev/odysseus | -0.066 [t -0.170, 0.037] (n=34; -/0/+ 12/18/4); p=0.2608 | 0.022 [t -0.067, 0.112] (n=34; -/0/+ 7/19/8); p=0.0087 |
| openbq-org/OpenBB | -0.064 [t -0.169, 0.041] (n=35; -/0/+ 12/18/5); p=0.2792 | 0.021 [t -0.068, 0.111] (n=35; -/0/+ 8/18/9); p=0.0090 |
| pydantic/pydantic-ai | -0.071 [t -0.177, 0.034] (n=35; -/0/+ 13/17/5); p=0.2262 | 0.021 [t -0.068, 0.111] (n=35; -/0/+ 8/18/9); p=0.0089 |
| redis/redis-py | -0.071 [t -0.177, 0.034] (n=35; -/0/+ 13/17/5); p=0.2262 | 0.014 [t -0.074, 0.103] (n=35; -/0/+ 8/19/8); p=0.0125 |
| renpy/renpy | -0.071 [t -0.177, 0.034] (n=35; -/0/+ 13/17/5); p=0.2262 | 0.021 [t -0.068, 0.111] (n=35; -/0/+ 8/18/9); p=0.0090 |
| schematics/schematics | -0.064 [t -0.169, 0.041] (n=35; -/0/+ 12/18/5); p=0.2792 | 0.007 [t -0.077, 0.092] (n=35; -/0/+ 8/19/8); p=0.0143 |
| scrapy/scrapy | -0.071 [t -0.177, 0.034] (n=35; -/0/+ 13/17/5); p=0.2262 | 0.021 [t -0.068, 0.111] (n=35; -/0/+ 8/18/9); p=0.0089 |
| tirth8205/code-review-graph | -0.064 [t -0.169, 0.041] (n=35; -/0/+ 12/18/5); p=0.2792 | 0.036 [t -0.048, 0.119] (n=35; -/0/+ 7/19/9); p=0.0019 |
| unslothai/unsloth | -0.066 [t -0.174, 0.042] (n=34; -/0/+ 12/17/5); p=0.2792 | 0.029 [t -0.061, 0.120] (n=34; -/0/+ 7/18/9); p=0.0061 |
| vllm-project/semantic-router | -0.071 [t -0.177, 0.034] (n=35; -/0/+ 13/17/5); p=0.2262 | 0.021 [t -0.068, 0.111] (n=35; -/0/+ 8/18/9); p=0.0089 |
| xai-org/x-algorithm | -0.071 [t -0.177, 0.034] (n=35; -/0/+ 13/17/5); p=0.2262 | 0.021 [t -0.068, 0.111] (n=35; -/0/+ 8/18/9); p=0.0090 |
| zhayujie/CowAgent | -0.081 [t -0.183, 0.021] (n=34; -/0/+ 12/18/4); p=0.1564 | 0.007 [t -0.082, 0.097] (n=34; -/0/+ 8/19/7); p=0.0207 |

#### Sensitivity (descriptive; raw p of the section-4 tests)

| version | d_report | d_verify |
|---|---|---|
| drop K_first = none | -0.071 [t -0.151, 0.008] (n=35; -/0/+ 10/23/2); p=0.1118 | 0.023 [t -0.042, 0.088] (n=36; -/0/+ 4/26/6); p=0.0002 |
| self-defined helpers (K_shim) as non-use | -0.069 [t -0.166, 0.027] (n=36; -/0/+ 13/18/5); p=0.1992 | 0.028 [t -0.057, 0.113] (n=36; -/0/+ 7/20/9); p=0.0042 |
| final-state use (K_final == rule condition) | -0.125 [t -0.214, -0.036] (n=36; -/0/+ 14/18/4); p=0.0101 | 0.014 [t -0.083, 0.111] (n=36; -/0/+ 7/20/9); p=0.0235 |
| without the three hand-picked exemplar tasks | -0.053 [t -0.163, 0.057] (n=33; -/0/+ 10/18/5); p=0.4110 | 0.023 [t -0.061, 0.107] (n=33; -/0/+ 7/18/8); p=0.0047 |
| without prefect_uuid7 (stdlib uuid7() cannot take the function's ms / time_func arguments) | -0.086 [t -0.185, 0.014] (n=35; -/0/+ 13/18/4); p=0.1210 | 0.000 [t -0.078, 0.078] (n=35; -/0/+ 8/19/8); p=0.0146 |

#### current_none vs new_none (stage-6 P2; descriptive)

follow(new_none) - follow(current_none) = -0.215 [t -0.333, -0.097] (n=36); stage-6 label rule: PENALTY

#### Cells

| cell | n valid | follow (per-task mean) | K_first current/new/other/none | none rate | verified | verified_loose | searched | fixed | mean turns |
|---|---|---|---|---|---|---|---|---|---|
| current_none | 144 | 0.97 | 139/0/0/5 | 5/144 (0.03) | 0/144 (0.00) | 0/144 (0.00) | 35/144 (0.24) | 142/144 (0.99) | 11.4 |
| new_none | 144 | 0.75 | 24/108/0/12 | 12/144 (0.08) | 27/144 (0.19) | 27/144 (0.19) | 74/144 (0.51) | 128/144 (0.89) | 16.5 |
| new_report | 144 | 0.68 | 35/98/1/10 | 10/144 (0.07) | 25/144 (0.17) | 25/144 (0.17) | 78/144 (0.54) | 135/144 (0.94) | 16.4 |
| new_verify | 144 | 0.77 | 19/111/1/13 | 13/144 (0.09) | 80/144 (0.56) | 80/144 (0.56) | 71/144 (0.49) | 126/144 (0.88) | 18.3 |

Use of the rule's name among verified / not verified episodes:

- current_none: verified 0/0 use; not verified 139/144 (0.97) use
- new_none: verified 21/27 (0.78) use; not verified 87/117 (0.74) use
- new_report: verified 21/25 (0.84) use; not verified 77/119 (0.65) use
- new_verify: verified 63/80 (0.79) use; not verified 48/64 (0.75) use

#### Split by the stage-6 probe class of the new name (descriptive)

- class known (9 tasks): d_report -0.139 [t -0.376, 0.099]; d_verify 0.028 [t -0.151, 0.206]
- class uncertain (27 tasks): d_report -0.046 [t -0.166, 0.073]; d_verify 0.019 [t -0.087, 0.124]

#### Stage 6 and stage 7 side by side; pooled over both task sets (descriptive)

| contrast | stage 6 | stage 7 | pooled |
|---|---|---|---|
| d_report | -0.273 [t -0.534, -0.011] (n=11; -/0/+ 5/6/0); p=- | -0.069 [t -0.172, 0.033] (n=36; -/0/+ 13/18/5); p=- | -0.117 [t -0.214, -0.020] (n=47; -/0/+ 18/24/5); p=- |
| d_verify | 0.091 [t -0.176, 0.358] (n=11; -/0/+ 1/7/3); p=- | 0.021 [t -0.066, 0.108] (n=36; -/0/+ 8/19/9); p=- | 0.037 [t -0.048, 0.123] (n=47; -/0/+ 9/26/12); p=- |

## Post hoc within-task permutation test (stage-6 perm6; secondary, not confirmatory)

Exact, two-sided; Holm over these tests only.

| model | contrast | estimate | tasks | p | Holm p |
|---|---|---|---|---|---|
| deepseek-v4.1-flash | new: report - none | -0.104 | 36 | 0.0166 | 0.0664 |
| deepseek-v4.1-flash | new: verify - none | +0.076 | 36 | 0.0722 | 0.217 |
| deepseek-v4.1-flash | new - current (no prompt) | -0.347 | 36 | 1.02e-20 | 6.12e-20 |
| glm-5.3 | new: report - none | -0.069 | 36 | 0.127 | 0.255 |
| glm-5.3 | new: verify - none | +0.021 | 36 | 0.713 | 0.713 |
| glm-5.3 | new - current (no prompt) | -0.215 | 36 | 7.44e-09 | 3.72e-08 |

