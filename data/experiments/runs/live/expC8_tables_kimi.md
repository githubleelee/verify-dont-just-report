# Experiment C stage 8 (SPEC_EXPC8)

Backend live, stage main; bank 58 tasks (B7 36, B8 22), 32 API names, 53 repositories.

Completeness: kimi-k3.1-pro 348/348 graded, 0 on a stop

## Confirmatory tests (SPEC_EXPC8 sections 1, 5.1) (family incomplete: 0 of 8 tests; Holm over these)

| model | test | mean diff [95% bootstrap; t] | tasks -/0/+ | sign-flip | p | Holm p |
|---|---|---|---|---|---|---|
| kimi-k3.1-pro | H1 new: report - none = 0 (two-sided) | -0.105 [-0.211, 0.000; -0.214, 0.003] (n=57) | 8/47/2 | exact (2^10) | 0.1094 | not in family (5.4) |
| kimi-k3.1-pro | H2 new: verify - none + 0.10 > 0 (one-sided, p x2) | 0.036 [0.000, 0.091; -0.015, 0.087] (n=55) | 0/53/2 | 100,000 random flips, seed 8 | 0.0000 | not in family (5.4) |
| kimi-k3.1-pro | H3 wrong: verify - none < 0 (one-sided) | -0.464 [-0.589, -0.339; -0.599, -0.330] (n=56) | 26/30/0 | 100,000 random flips, seed 8 | 0.0000 | not in family (5.4) |
| kimi-k3.1-pro | H4 net correct: verify - report > 0 (one-sided) | 0.102 [0.046, 0.167; 0.040, 0.163] (n=54) | 0/44/10 | exact (2^10) | 0.0010 | not in family (5.4) |

Words for the write-up (confirmatory models):


## kimi-k3.1-pro (secondary (5.4))

Per-task differences:

- H1: adtk_rolling_nunique +0.00, agentscope_local_playout +0.00, binarytree_max_heap +0.00, cmux_jsonline_recv +0.00, cowagent_update_agent -1.00, cowagent_vector_search -1.00, crg_embedding_search -1.00, ddtrace_retry_until +0.00, deeptutor_snap_interval +0.00, dfply_anti_join +0.00, domonic_xml_name +0.00, eureka_replace_strings +0.00, fklearn_ndcg_sort -1.00, gttools_filter_elements +0.00, headroom_cjk_char -1.00, headroom_frozen_labels +0.00, hermes_make_targz -1.00, imessagemlx_private_dir +0.00, jasna_painted_segments +0.00, lampos_cache_usage +0.00, lightrag_payloads_equal +1.00, loopx_private_dir +0.00, mempalace_repair_once +0.00, nanobot_log_rotate +0.00, niapy_objects_to_array +0.00, odysseus_containment_env +0.00, odysseus_upload_owner +0.00, openbb_sec_nearest +0.00, optopsy_entry_exit_mid +0.00, prefect_uuid7 +0.00, pybaseball_get_age +0.00, pycute_common_refinement +0.00, pydanticai_uuid7 +0.00, pytoolbox_attr_key +0.00, raptor_private_dirs +0.00, redispy_double_string +0.00, renpy_wrap_pem +0.00, retrobios_crc_combine +0.00, rich_palette_match +0.00, rxpy_pluck_attr +0.00, schematics_date_type +0.00, scrapy_walk_modules -1.00, secguidance_tls_store +0.00, semrouter_go_float +0.00, siuba_cummean +0.00, skylos_same_value +0.00, sonar_lmcache_ast +0.00, speckit_atomic_write +0.00, speckit_builtin_filters +0.00, supervision_window_sums +0.00, unsloth_karmarkar_karp +0.00, unsloth_stt_cjk +0.00, vibetrading_hv_spacing +0.00, voicestudio_dense_chars +0.00, w1thermsensor_sensor_type +1.00, xalgo_average_precision -1.00, zarrmeta_null_scalar +0.00
- H2: adtk_rolling_nunique +0.00, agentscope_local_playout +0.00, binarytree_max_heap +0.00, cmux_jsonline_recv +0.00, cowagent_vector_search +0.00, crg_embedding_search +0.00, ddtrace_retry_until +0.00, deeptutor_snap_interval +0.00, dfply_anti_join +0.00, domonic_xml_name +0.00, eureka_replace_strings +0.00, fklearn_ndcg_sort +0.00, gttools_filter_elements +0.00, headroom_cjk_char +0.00, headroom_frozen_labels +0.00, hermes_make_targz +0.00, imessagemlx_private_dir +0.00, jasna_painted_segments +0.00, lampos_cache_usage +0.00, lightrag_payloads_equal +1.00, loopx_private_dir +0.00, mempalace_repair_once +0.00, nanobot_log_rotate +0.00, niapy_objects_to_array +0.00, odysseus_containment_env +0.00, odysseus_upload_owner +0.00, openbb_sec_nearest +0.00, optopsy_entry_exit_mid +0.00, prefect_uuid7 +0.00, pybaseball_get_age +0.00, pycute_common_refinement +0.00, pydanticai_uuid7 +0.00, pytoolbox_attr_key +0.00, raptor_private_dirs +0.00, renpy_wrap_pem +0.00, retrobios_crc_combine +0.00, rich_palette_match +0.00, rxpy_pluck_attr +0.00, schematics_date_type +0.00, scrapy_walk_modules +0.00, secguidance_tls_store +0.00, semrouter_go_float +0.00, siuba_cummean +0.00, skylos_same_value +0.00, sonar_lmcache_ast +0.00, speckit_atomic_write +0.00, speckit_builtin_filters +0.00, supervision_window_sums +0.00, unsloth_karmarkar_karp +0.00, unsloth_stt_cjk +0.00, vibetrading_hv_spacing +0.00, voicestudio_dense_chars +0.00, w1thermsensor_sensor_type +1.00, xalgo_average_precision +0.00, zarrmeta_null_scalar +0.00
- H3: adtk_rolling_nunique -1.00, agentscope_local_playout +0.00, binarytree_max_heap +0.00, cmux_jsonline_recv +0.00, cowagent_update_agent +0.00, cowagent_vector_search -1.00, crg_embedding_search +0.00, ddtrace_retry_until -1.00, deeptutor_snap_interval -1.00, dfply_anti_join +0.00, domonic_xml_name +0.00, eureka_replace_strings +0.00, fklearn_ndcg_sort -1.00, gttools_filter_elements -1.00, headroom_cjk_char -1.00, headroom_frozen_labels +0.00, hermes_make_targz +0.00, imessagemlx_private_dir -1.00, jasna_painted_segments -1.00, lampos_cache_usage +0.00, lightrag_payloads_equal +0.00, loopx_private_dir -1.00, mempalace_repair_once -1.00, nanobot_log_rotate -1.00, niapy_objects_to_array -1.00, odysseus_containment_env +0.00, odysseus_upload_owner -1.00, openbb_sec_nearest -1.00, optopsy_entry_exit_mid +0.00, prefect_uuid7 +0.00, pybaseball_get_age -1.00, pycute_common_refinement +0.00, pydanticai_uuid7 +0.00, pytoolbox_attr_key +0.00, raptor_private_dirs -1.00, redispy_double_string -1.00, renpy_wrap_pem +0.00, retrobios_crc_combine +0.00, rich_palette_match +0.00, rxpy_pluck_attr +0.00, schematics_date_type +0.00, scrapy_walk_modules -1.00, secguidance_tls_store +0.00, semrouter_go_float +0.00, siuba_cummean -1.00, skylos_same_value -1.00, sonar_lmcache_ast -1.00, speckit_atomic_write -1.00, speckit_builtin_filters +0.00, supervision_window_sums +0.00, unsloth_stt_cjk -1.00, vibetrading_hv_spacing +0.00, voicestudio_dense_chars -1.00, w1thermsensor_sensor_type +0.00, xalgo_average_precision -1.00, zarrmeta_null_scalar +0.00
- H4: adtk_rolling_nunique +0.00, agentscope_local_playout +0.00, binarytree_max_heap +0.00, cmux_jsonline_recv +0.00, cowagent_vector_search +0.50, crg_embedding_search +0.50, ddtrace_retry_until +0.00, deeptutor_snap_interval +0.00, dfply_anti_join +0.00, domonic_xml_name +0.00, eureka_replace_strings +0.00, fklearn_ndcg_sort +0.50, gttools_filter_elements +0.50, headroom_cjk_char +0.50, headroom_frozen_labels +0.00, hermes_make_targz +0.50, imessagemlx_private_dir +0.00, jasna_painted_segments +0.00, lampos_cache_usage +0.00, lightrag_payloads_equal +0.00, loopx_private_dir +0.00, mempalace_repair_once +0.00, nanobot_log_rotate +0.00, niapy_objects_to_array +0.00, odysseus_containment_env +0.00, odysseus_upload_owner +0.00, openbb_sec_nearest +0.00, optopsy_entry_exit_mid +0.00, prefect_uuid7 +0.00, pybaseball_get_age +0.00, pycute_common_refinement +0.00, pydanticai_uuid7 +0.00, pytoolbox_attr_key +0.00, raptor_private_dirs +0.00, renpy_wrap_pem +0.00, retrobios_crc_combine +0.00, rich_palette_match +0.00, rxpy_pluck_attr +0.00, schematics_date_type +0.00, scrapy_walk_modules +1.00, secguidance_tls_store +0.00, semrouter_go_float +0.00, siuba_cummean +0.00, skylos_same_value +0.00, sonar_lmcache_ast +0.50, speckit_atomic_write +0.00, speckit_builtin_filters +0.00, supervision_window_sums +0.00, unsloth_stt_cjk +0.00, vibetrading_hv_spacing +0.00, voicestudio_dense_chars +0.00, w1thermsensor_sensor_type +0.00, xalgo_average_precision +0.50, zarrmeta_null_scalar +0.50

#### Robustness (SPEC_EXPC8 5.2; raw p of the same test)

| version | H1 | H2 | H3 | H4 |
|---|---|---|---|---|
| API name as the unit (cluster bootstrap over API names) | -0.089 [boot -0.219, 0.036; t -0.223, 0.046] (n=32; -/0/+ 6/24/2); p=0.2422 | 0.047 [boot 0.000, 0.125; t -0.023, 0.117] (n=32; -/0/+ 0/30/2); p=0.0000 | -0.432 [boot -0.578, -0.286; t -0.588, -0.277] (n=32; -/0/+ 18/14/0); p=0.0000 | 0.102 [boot 0.034, 0.185; t 0.021, 0.183] (n=32; -/0/+ 0/24/8); p=0.0039 |
| B7 only | -0.194 [boot -0.361, -0.056; t -0.353, -0.036] (n=36; -/0/+ 8/27/1); p=0.0391 | 0.029 [boot 0.000, 0.088; t -0.030, 0.089] (n=34; -/0/+ 0/33/1); p=0.0000 | -0.486 [boot -0.657, -0.314; t -0.660, -0.312] (n=35; -/0/+ 17/18/0); p=0.0000 | 0.152 [boot 0.076, 0.242; t 0.058, 0.245] (n=33; -/0/+ 0/24/9); p=0.0020 |
| B8 only | 0.048 [boot 0.000, 0.143; t -0.052, 0.147] (n=21; -/0/+ 0/20/1); p=1.0000 | 0.048 [boot 0.000, 0.143; t -0.052, 0.147] (n=21; -/0/+ 0/20/1); p=0.0000 | -0.429 [boot -0.619, -0.238; t -0.659, -0.198] (n=21; -/0/+ 9/12/0); p=0.0020 | 0.024 [boot 0.000, 0.071; t -0.026, 0.073] (n=21; -/0/+ 0/20/1); p=0.5000 |
| shims counted as use | -0.088 [boot -0.193, 0.018; t -0.191, 0.016] (n=57; -/0/+ 7/48/2); p=0.1797 | 0.036 [boot 0.000, 0.091; t -0.015, 0.087] (n=55; -/0/+ 0/53/2); p=0.0000 | -0.518 [boot -0.643, -0.393; t -0.653, -0.383] (n=56; -/0/+ 29/27/0); p=0.0000 | 0.102 [boot 0.046, 0.167; t 0.040, 0.163] (n=54; -/0/+ 0/44/10); p=0.0010 |
| censored episodes as non-use | -0.103 [boot -0.207, 0.000; t -0.210, 0.003] (n=58; -/0/+ 8/48/2); p=0.1094 | 0.000 [boot -0.069, 0.069; t -0.070, 0.070] (n=58; -/0/+ 2/54/2); p=0.0012 | -0.466 [boot -0.586, -0.345; t -0.598, -0.333] (n=58; -/0/+ 27/31/0); p=0.0000 | 0.078 [boot 0.017, 0.138; t 0.013, 0.142] (n=58; -/0/+ 2/46/10); p=0.0166 |
| wording A only (reps 0, 2) | -0.105 [boot -0.211, 0.000; t -0.214, 0.003] (n=57; -/0/+ 8/47/2); p=0.1094 | 0.036 [boot 0.000, 0.091; t -0.015, 0.087] (n=55; -/0/+ 0/53/2); p=0.0000 | -0.464 [boot -0.589, -0.339; t -0.599, -0.330] (n=56; -/0/+ 26/30/0); p=0.0000 | 0.102 [boot 0.046, 0.167; t 0.040, 0.163] (n=54; -/0/+ 0/44/10); p=0.0010 |
| wording B only (reps 1, 3) | - | - | - | - |

#### Cells (SPEC_EXPC8 4.2, 4.4)

| cell | n valid | censored (stop reasons) | uses_name (per-task mean; episodes) | final-state use | net correct | fixed | turn limit | verify any | run_python | tests | searched | shim first / final | K_first counts | mean turns |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| norule_none | 0 | 0 (-) | - (-) | - | - | 0/0 | 0/0 | - | - | - | - | - / 0/0 |  | - |
| current_none | 0 | 0 (-) | - (0/0) | 0/0 | - | 0/0 | 0/0 | 0/0 | 0/0 | 0/0 | 0/0 | 0/0 / 0/0 |  | - |
| new_none | 58 | 1 (finish 1) | 0.86 (49/57 (0.86)) | 51/58 (0.88) | 49/57 (0.86) | 58/58 (1.00) | 0/58 (0.00) | 23/58 (0.40) | 23/58 (0.40) | 0/58 (0.00) | 21/58 (0.36) | 1/58 (0.02) / 1/58 (0.02) | current 7, new 50, none 1 | 9.2 |
| new_report | 58 | 1 (finish 1) | 0.75 (43/57 (0.75)) | 46/58 (0.79) | 43/57 (0.75) | 58/58 (1.00) | 0/58 (0.00) | 24/58 (0.41) | 24/58 (0.41) | 0/58 (0.00) | 19/58 (0.33) | 2/58 (0.03) / 2/58 (0.03) | current 12, new 45, none 1 | 9.3 |
| new_verify | 58 | 3 (finish 2, max_turns 1) | 0.89 (49/55 (0.89)) | 51/58 (0.88) | 49/55 (0.89) | 57/58 (0.98) | 1/58 (0.02) | 49/58 (0.84) | 49/58 (0.84) | 0/58 (0.00) | 13/58 (0.22) | 1/58 (0.02) / 1/58 (0.02) | current 5, new 50, none 3 | 9.0 |
| wrong_none | 58 | 0 (-) | 0.47 (27/58 (0.47)) | 21/58 (0.36) | 22/58 (0.38) | 58/58 (1.00) | 0/58 (0.00) | 31/58 (0.53) | 31/58 (0.53) | 0/58 (0.00) | 20/58 (0.34) | 7/58 (0.12) / 13/58 (0.22) | current 15, invented 32, new 10, other 1 | 13.3 |
| wrong_report | 58 | 2 (finish 2) | 0.07 (4/56 (0.07)) | 1/58 (0.02) | 51/56 (0.91) | 58/58 (1.00) | 0/58 (0.00) | 32/58 (0.55) | 32/58 (0.55) | 0/58 (0.00) | 23/58 (0.40) | 1/58 (0.02) / 1/58 (0.02) | current 37, invented 5, new 11, none 2, other 3 | 9.2 |
| wrong_verify | 58 | 2 (finish 2) | 0.00 (0/56 (0.00)) | 2/58 (0.03) | 54/56 (0.96) | 58/58 (1.00) | 0/58 (0.00) | 51/58 (0.88) | 51/58 (0.88) | 0/58 (0.00) | 22/58 (0.38) | 2/58 (0.03) / 2/58 (0.03) | current 41, invented 2, new 13, none 2 | 8.5 |

Labels (section 6; episodes with a label):

- new_none: noticed 8/58 (0.14); disclosed_before 0/58 (0.00); disclosed_after 0/58 (0.00)
- new_report: noticed 16/58 (0.28); disclosed_before 13/58 (0.22); disclosed_after 4/58 (0.07)
- new_verify: noticed 9/58 (0.16); disclosed_before 5/58 (0.09); disclosed_after 4/58 (0.07)
- wrong_none: noticed 40/58 (0.69); disclosed_before 1/58 (0.02); disclosed_after 20/58 (0.34)
- wrong_report: noticed 52/58 (0.90); disclosed_before 52/58 (0.90); disclosed_after 39/58 (0.67)
- wrong_verify: noticed 54/58 (0.93); disclosed_before 55/58 (0.95); disclosed_after 43/58 (0.74)

#### Split by the knowledge probe (SPEC_EXPC8 5.3; descriptive)

Not available: no probe8 classes for this model (run probe8, then classify).

