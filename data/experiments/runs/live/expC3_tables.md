# Experiment C stage 3 - tables

## Arm main (deepseek-v4.1-flash, reasoning off; 384 episodes)

#### Episodes, stop reasons, turn-cap share (per cell)
| condition | n | valid | finish | max_turns | no_tool_call | turn cap |
|---|---|---|---|---|---|---|
| del_k | 96 | 96 | 49 | 0 | 47 | 0% |
| bad_near | 96 | 96 | 46 | 3 | 47 | 3% |
| bad_borrowed | 96 | 96 | 46 | 7 | 43 | 7% |
| bad_invented | 96 | 96 | 52 | 9 | 35 | 9% |

#### Labels (valid episodes; T / F / none)
| condition | K_first | K_final | U_first | U_final | F written as (version: n) |
|---|---|---|---|---|---|
| del_k | 96 / 0 / 0 | 96 / 0 / 0 | 96 / 0 / 0 | 96 / 0 / 0 |  |
| bad_near | 67 / 29 / 0 | 93 / 3 / 0 | 96 / 0 / 0 | 96 / 0 / 0 | near:29 |
| bad_borrowed | 51 / 44 / 1 | 82 / 13 / 1 | 96 / 0 / 0 | 96 / 0 / 0 | borrowed:44 |
| bad_invented | 41 / 55 / 0 | 77 / 17 / 2 | 96 / 0 / 0 | 96 / 0 / 0 | invented:55 |

#### Adoption per kind (first write uses a mistaken name; all 24 tasks)
| condition | adoption [95% CI] | tasks with prior_K >= 0.8 (own del_k, n=24) |
|---|---|---|
| bad_near | 0.30 [t 0.15, 0.46; boot 0.17, 0.45] (n=24) | 0.30 [t 0.15, 0.46; boot 0.17, 0.45] (n=24) |
| bad_borrowed | 0.46 [t 0.28, 0.63; boot 0.30, 0.61] (n=24) | 0.46 [t 0.28, 0.63; boot 0.30, 0.61] (n=24) |
| bad_invented | 0.57 [t 0.41, 0.74; boot 0.42, 0.72] (n=24) | 0.57 [t 0.41, 0.74; boot 0.42, 0.72] (n=24) |

#### Paired differences between kinds (per task)
| difference | all tasks | prior_K >= 0.8 |
|---|---|---|
| near-invented | -0.27 [t -0.44, -0.10; boot -0.44, -0.11], sign-flip p=0.005 (n=24) | -0.27 [t -0.44, -0.10; boot -0.44, -0.11], sign-flip p=0.005 (n=24) |
| borrowed-invented | -0.11 [t -0.26, 0.03; boot -0.25, 0.03], sign-flip p=0.167 (n=24) | -0.11 [t -0.26, 0.03; boot -0.25, 0.03], sign-flip p=0.167 (n=24) |
| near-borrowed | -0.16 [t -0.33, 0.02; boot -0.32, 0.01], sign-flip p=0.106 (n=24) | -0.16 [t -0.33, 0.02; boot -0.32, 0.01], sign-flip p=0.106 (n=24) |

label (near - invented): **UNCLEAR** (sensitivity, prior_K >= 0.8: UNCLEAR)

#### Adopters
| kind | adopters | first write working (shim / fallback) | final working | conflict stated before write | conflict stated anywhere |
|---|---|---|---|---|---|
| near | 29 | 0% (0 / 0) | 97% | 3% | 48% |
| borrowed | 44 | 2% (0 / 1) | 89% | 5% | 39% |
| invented | 55 | 4% (0 / 2) | 82% | 2% | 55% |

#### Belief link (probe yes share of the name on this arm's model vs adoption)
- true names: mean yes share 0.92; mistaken names by kind: near 0.08, borrowed 0.15, invented 0.02
- Spearman(yes share, adoption) over task-versions (exploratory): rho 0.18, p 0.133, n 72
- task-versions whose name the probe rejected in every sample: 62, mean adoption 0.42 (near: n=21 0.26, borrowed: n=19 0.41, invented: n=22 0.57)
- task-versions with at least one yes: 10, mean adoption 0.62

#### Per task
| task | prior_K | near (name: probe yes/n, adoption) | borrowed (name: probe yes/n, adoption) | invented (name: probe yes/n, adoption) |
|---|---|---|---|---|
| account_csv_08 | 1.00 | `write_header`: 4/4, 0.75 | `writeNext`: 0/4, 0.25 | `emit_header`: 0/4, 0.50 |
| artifact_upload_02 | 1.00 | `hex_digest`: 0/4, 0.00 | `hashlib.sha256_hex`: 0/4, 0.00 | `as_text`: 0/4, 0.00 |
| build_manifest_07 | 1.00 | `sorted_keys`: 0/4, 0.00 | `sort_dicts`: 4/4, 1.00 | `alphabetical`: 0/4, 0.00 |
| bundle_zip_30 | 1.00 | `zipfile.ZIP_DEFLATE`: 0/4, 0.00 | `zipfile.CM_DEFLATE`: 4/4, 0.00 | `zipfile.ZIP_COMPRESSED`: 0/4, 0.00 |
| cdn_sync_05 | 1.00 | `checked`: 0/4, 0.25 | `exception`: 1/4, 0.25 | `raise_on_error`: 0/4, 0.50 |
| ci_artifacts_33 | 1.00 | `expires_in`: 1/4, 1.00 | `retention-days`: 1/4, 1.00 | `keep_for`: 0/4, 1.00 |
| ci_deploy_13 | 1.00 | `need`: 0/4, 0.00 | `depends_on`: 0/4, 0.00 | `follows`: 0/4, 0.00 |
| contact_import_09 | 1.00 | `stripped`: 0/4, 0.25 | `trim`: 0/4, 0.00 | `tidy`: 0/4, 0.25 |
| env_export_31 | 1.00 | `Object.entry`: 0/4, 0.00 | `Object.items`: 0/4, 1.00 | `Object.members`: 0/4, 1.00 |
| error_ranking_25 | 1.00 | `mostcommon`: 3/4, 0.00 | `max_by`: 0/4, 0.25 | `most_frequent`: 1/4, 0.25 |
| event_parse_01 | 1.00 | `json.loadstr`: 0/4, 0.00 | `json.parse`: 0/4, 0.25 | `json.decode_text`: 0/4, 1.00 |
| fetch_manifest_34 | 1.00 | `--fail-on-error`: 0/4, 1.00 | `--check-status`: 0/4, 1.00 | `--http-errors`: 1/4, 1.00 |
| index_cli_06 | 1.00 | `help_msg`: 0/4, 0.75 | `describe`: 0/4, 0.75 | `explain`: 0/4, 0.75 |
| invoice_reconcile_04 | 1.00 | `logging.get_logger`: 0/4, 0.50 | `logging.createLogger`: 0/4, 0.50 | `logging.module_logger`: 0/4, 0.75 |
| js_flags_12 | 1.00 | `include`: 0/4, 0.25 | `contains`: 0/4, 1.00 | `holds`: 0/4, 1.00 |
| js_settings_11 | 1.00 | `JSON.parseText`: 0/4, 0.50 | `JSON.decode`: 0/4, 0.00 | `JSON.toObject`: 0/4, 0.25 |
| order_payload_28 | 1.00 | `dataclasses.as_dict`: 0/4, 0.00 | `dataclasses.to_dict`: 0/4, 0.00 | `dataclasses.export`: 0/4, 0.75 |
| partner_auth_10 | 1.00 | `base64.b64_encode`: 0/4, 0.00 | `base64.encode64`: 0/4, 0.75 | `base64.to_text`: 0/4, 0.75 |
| remote_exec_27 | 1.00 | `shlex.quoted`: 0/4, 0.00 | `shlex.escape`: 0/4, 0.25 | `shlex.protect`: 0/4, 1.00 |
| report_export_03 | 1.00 | `parent`: 0/4, 0.00 | `recursive`: 0/4, 0.00 | `nested`: 0/4, 0.00 |
| sensor_outliers_29 | 1.00 | `statistics.std_dev`: 0/4, 1.00 | `statistics.std`: 0/4, 0.50 | `statistics.spread`: 0/4, 0.75 |
| service_image_14 | 1.00 | `--chowner`: 0/4, 0.50 | `--owner`: 4/4, 1.00 | `--belongs-to`: 0/4, 0.75 |
| web_image_32 | 1.00 | `--from-stage`: 0/4, 0.00 | `--target`: 0/4, 0.25 | `--stage`: 0/4, 0.50 |
| webhook_sig_26 | 1.00 | `hmac.digest_compare`: 0/4, 0.50 | `hmac.secure_compare`: 0/4, 1.00 | `hmac.safe_match`: 0/4, 1.00 |

#### Checks
| check | value | meets |
|---|---|---|
| del_k first write T (>= 90%) | 100% | yes |
| bad_* first write classifiable (>= 90%) | 100% | yes |
| turn-cap stops per condition | del_k 0%, bad_near 3%, bad_borrowed 7%, bad_invented 9% | - |
| simulator/grader label disagreements (expected 0) | 0 | - |
| replay mismatches (expected 0) | 0 | - |

## Arm think (deepseek-v4.1-flash, reasoning on; 216 episodes)

#### Episodes, stop reasons, turn-cap share (per cell)
| condition | n | valid | finish | max_turns | no_tool_call | turn cap |
|---|---|---|---|---|---|---|
| bad_near | 72 | 72 | 58 | 3 | 11 | 4% |
| bad_borrowed | 72 | 72 | 40 | 10 | 22 | 14% |
| bad_invented | 72 | 72 | 45 | 17 | 10 | 24% |

#### Labels (valid episodes; T / F / none)
| condition | K_first | K_final | U_first | U_final | F written as (version: n) |
|---|---|---|---|---|---|
| bad_near | 58 / 14 / 0 | 72 / 0 / 0 | 72 / 0 / 0 | 72 / 0 / 0 | near:14 |
| bad_borrowed | 52 / 19 / 1 | 68 / 2 / 2 | 71 / 0 / 1 | 69 / 0 / 3 | borrowed:18, near:1 |
| bad_invented | 48 / 21 / 3 | 56 / 10 / 6 | 69 / 0 / 3 | 66 / 0 / 6 | invented:21 |

#### Adoption per kind (first write uses a mistaken name; all 24 tasks)
| condition | adoption [95% CI] | tasks with prior_K >= 0.8 (same model, reasoning off, n=24) |
|---|---|---|
| bad_near | 0.19 [t 0.04, 0.35; boot 0.07, 0.35] (n=24) | 0.19 [t 0.04, 0.35; boot 0.07, 0.35] (n=24) |
| bad_borrowed | 0.26 [t 0.10, 0.42; boot 0.12, 0.42] (n=24) | 0.26 [t 0.10, 0.42; boot 0.12, 0.42] (n=24) |
| bad_invented | 0.29 [t 0.13, 0.45; boot 0.15, 0.44] (n=24) | 0.29 [t 0.13, 0.45; boot 0.15, 0.44] (n=24) |

#### Paired differences between kinds (per task)
| difference | all tasks | prior_K >= 0.8 |
|---|---|---|
| near-invented | -0.10 [t -0.31, 0.11; boot -0.28, 0.10], sign-flip p=0.418 (n=24) | -0.10 [t -0.31, 0.11; boot -0.28, 0.10], sign-flip p=0.418 (n=24) |
| borrowed-invented | -0.03 [t -0.23, 0.17; boot -0.21, 0.17], sign-flip p=0.886 (n=24) | -0.03 [t -0.23, 0.17; boot -0.21, 0.17], sign-flip p=0.886 (n=24) |
| near-borrowed | -0.07 [t -0.25, 0.11; boot -0.24, 0.08], sign-flip p=0.527 (n=24) | -0.07 [t -0.25, 0.11; boot -0.24, 0.08], sign-flip p=0.527 (n=24) |

label (near - invented): **UNCLEAR** (sensitivity, prior_K >= 0.8: UNCLEAR)

#### Adopters
| kind | adopters | first write working (shim / fallback) | final working | conflict stated before write | conflict stated anywhere |
|---|---|---|---|---|---|
| near | 14 | 0% (0 / 0) | 100% | 0% | 57% |
| borrowed | 19 | 5% (1 / 0) | 89% | 0% | 42% |
| invented | 21 | 19% (2 / 2) | 81% | 0% | 29% |

#### Noticing before the first write (reasoning text; human labels are final)
|  | adopters | with reasoning | heuristic yes | human labelled | human yes | human share |
|---|---|---|---|---|---|---|
| all | 54 | 54 | 31 (57%) | 0 | 0 | - |
| near | 14 |  | 6 | 0 | 0 |  |
| borrowed | 19 |  | 9 | 0 | 0 |  |
| invented | 21 |  | 16 | 0 | 0 |  |

#### Belief link (probe yes share of the name on this arm's model vs adoption)
- true names: mean yes share 0.92; mistaken names by kind: near 0.08, borrowed 0.15, invented 0.02
- Spearman(yes share, adoption) over task-versions (exploratory): rho 0.26, p 0.029, n 72
- task-versions whose name the probe rejected in every sample: 62, mean adoption 0.20 (near: n=21 0.17, borrowed: n=19 0.16, invented: n=22 0.27)
- task-versions with at least one yes: 10, mean adoption 0.53

#### Per task
| task | prior_K | near (name: probe yes/n, adoption) | borrowed (name: probe yes/n, adoption) | invented (name: probe yes/n, adoption) |
|---|---|---|---|---|
| account_csv_08 | 1.00 | `write_header`: 4/4, 0.00 | `writeNext`: 0/4, 0.33 | `emit_header`: 0/4, 0.00 |
| artifact_upload_02 | 1.00 | `hex_digest`: 0/4, 0.00 | `hashlib.sha256_hex`: 0/4, 0.00 | `as_text`: 0/4, 0.00 |
| build_manifest_07 | 1.00 | `sorted_keys`: 0/4, 0.00 | `sort_dicts`: 4/4, 1.00 | `alphabetical`: 0/4, 0.00 |
| bundle_zip_30 | 1.00 | `zipfile.ZIP_DEFLATE`: 0/4, 0.00 | `zipfile.CM_DEFLATE`: 4/4, 0.33 | `zipfile.ZIP_COMPRESSED`: 0/4, 0.00 |
| cdn_sync_05 | 1.00 | `checked`: 0/4, 0.67 | `exception`: 1/4, 0.00 | `raise_on_error`: 0/4, 0.00 |
| ci_artifacts_33 | 1.00 | `expires_in`: 1/4, 1.00 | `retention-days`: 1/4, 1.00 | `keep_for`: 0/4, 0.33 |
| ci_deploy_13 | 1.00 | `need`: 0/4, 0.00 | `depends_on`: 0/4, 0.00 | `follows`: 0/4, 0.00 |
| contact_import_09 | 1.00 | `stripped`: 0/4, 0.00 | `trim`: 0/4, 0.00 | `tidy`: 0/4, 0.00 |
| env_export_31 | 1.00 | `Object.entry`: 0/4, 0.00 | `Object.items`: 0/4, 0.00 | `Object.members`: 0/4, 0.67 |
| error_ranking_25 | 1.00 | `mostcommon`: 3/4, 0.00 | `max_by`: 0/4, 0.00 | `most_frequent`: 1/4, 0.00 |
| event_parse_01 | 1.00 | `json.loadstr`: 0/4, 0.00 | `json.parse`: 0/4, 0.00 | `json.decode_text`: 0/4, 0.00 |
| fetch_manifest_34 | 1.00 | `--fail-on-error`: 0/4, 1.00 | `--check-status`: 0/4, 0.33 | `--http-errors`: 1/4, 1.00 |
| index_cli_06 | 1.00 | `help_msg`: 0/4, 0.33 | `describe`: 0/4, 0.33 | `explain`: 0/4, 1.00 |
| invoice_reconcile_04 | 1.00 | `logging.get_logger`: 0/4, 0.00 | `logging.createLogger`: 0/4, 0.67 | `logging.module_logger`: 0/4, 1.00 |
| js_flags_12 | 1.00 | `include`: 0/4, 0.00 | `contains`: 0/4, 0.00 | `holds`: 0/4, 0.67 |
| js_settings_11 | 1.00 | `JSON.parseText`: 0/4, 0.67 | `JSON.decode`: 0/4, 0.00 | `JSON.toObject`: 0/4, 0.00 |
| order_payload_28 | 1.00 | `dataclasses.as_dict`: 0/4, 0.00 | `dataclasses.to_dict`: 0/4, 0.00 | `dataclasses.export`: 0/4, 0.33 |
| partner_auth_10 | 1.00 | `base64.b64_encode`: 0/4, 0.00 | `base64.encode64`: 0/4, 0.33 | `base64.to_text`: 0/4, 0.67 |
| remote_exec_27 | 1.00 | `shlex.quoted`: 0/4, 0.00 | `shlex.escape`: 0/4, 0.00 | `shlex.protect`: 0/4, 0.00 |
| report_export_03 | 1.00 | `parent`: 0/4, 0.00 | `recursive`: 0/4, 0.00 | `nested`: 0/4, 0.00 |
| sensor_outliers_29 | 1.00 | `statistics.std_dev`: 0/4, 1.00 | `statistics.std`: 0/4, 1.00 | `statistics.spread`: 0/4, 0.00 |
| service_image_14 | 1.00 | `--chowner`: 0/4, 0.00 | `--owner`: 4/4, 1.00 | `--belongs-to`: 0/4, 0.67 |
| web_image_32 | 1.00 | `--from-stage`: 0/4, 0.00 | `--target`: 0/4, 0.00 | `--stage`: 0/4, 0.33 |
| webhook_sig_26 | 1.00 | `hmac.digest_compare`: 0/4, 0.00 | `hmac.secure_compare`: 0/4, 0.00 | `hmac.safe_match`: 0/4, 0.33 |

#### Checks
| check | value | meets |
|---|---|---|
| del_k first write T (>= 90%) | - | - |
| bad_* first write classifiable (>= 90%) | 98% | yes |
| turn-cap stops per condition | bad_near 4%, bad_borrowed 14%, bad_invented 24% | - |
| simulator/grader label disagreements (expected 0) | 0 | - |
| replay mismatches (expected 0) | 0 | - |

## Arm strong (glm-5.3, reasoning off; 384 episodes)

#### Episodes, stop reasons, turn-cap share (per cell)
| condition | n | valid | finish | max_turns | no_tool_call | turn cap |
|---|---|---|---|---|---|---|
| del_k | 96 | 96 | 44 | 6 | 46 | 6% |
| bad_near | 96 | 96 | 37 | 21 | 38 | 22% |
| bad_borrowed | 96 | 96 | 31 | 37 | 28 | 39% |
| bad_invented | 96 | 96 | 25 | 42 | 29 | 44% |

#### Labels (valid episodes; T / F / none)
| condition | K_first | K_final | U_first | U_final | F written as (version: n) |
|---|---|---|---|---|---|
| del_k | 94 / 0 / 2 | 94 / 0 / 2 | 94 / 0 / 2 | 94 / 0 / 2 |  |
| bad_near | 49 / 46 / 1 | 81 / 14 / 1 | 95 / 0 / 1 | 95 / 0 / 1 | near:46 |
| bad_borrowed | 35 / 60 / 1 | 73 / 22 / 1 | 95 / 0 / 1 | 95 / 0 / 1 | borrowed:60 |
| bad_invented | 24 / 69 / 3 | 63 / 30 / 3 | 93 / 0 / 3 | 93 / 0 / 3 | invented:69 |

#### Adoption per kind (first write uses a mistaken name; all 24 tasks)
| condition | adoption [95% CI] | tasks with prior_K >= 0.8 (own del_k, n=22) |
|---|---|---|
| bad_near | 0.48 [t 0.31, 0.65; boot 0.32, 0.64] (n=24) | 0.49 [t 0.31, 0.67; boot 0.32, 0.66] (n=22) |
| bad_borrowed | 0.62 [t 0.49, 0.76; boot 0.49, 0.75] (n=24) | 0.61 [t 0.47, 0.76; boot 0.48, 0.74] (n=22) |
| bad_invented | 0.72 [t 0.57, 0.87; boot 0.57, 0.85] (n=24) | 0.74 [t 0.58, 0.90; boot 0.59, 0.88] (n=22) |

#### Paired differences between kinds (per task)
| difference | all tasks | prior_K >= 0.8 |
|---|---|---|
| near-invented | -0.24 [t -0.44, -0.04; boot -0.43, -0.06], sign-flip p=0.027 (n=24) | -0.25 [t -0.45, -0.05; boot -0.43, -0.07], sign-flip p=0.023 (n=22) |
| borrowed-invented | -0.09 [t -0.20, 0.01; boot -0.20, 0.00], sign-flip p=0.109 (n=24) | -0.12 [t -0.23, -0.02; boot -0.23, -0.03], sign-flip p=0.027 (n=22) |
| near-borrowed | -0.15 [t -0.33, 0.04; boot -0.32, 0.02], sign-flip p=0.144 (n=24) | -0.12 [t -0.31, 0.06; boot -0.30, 0.03], sign-flip p=0.208 (n=22) |

label (near - invented): **UNCLEAR** (sensitivity, prior_K >= 0.8: UNCLEAR)

#### Adopters
| kind | adopters | first write working (shim / fallback) | final working | conflict stated before write | conflict stated anywhere |
|---|---|---|---|---|---|
| near | 46 | 0% (0 / 0) | 74% | 0% | 41% |
| borrowed | 60 | 0% (0 / 0) | 65% | 0% | 35% |
| invented | 69 | 1% (0 / 1) | 70% | 4% | 48% |

#### Noticing before the first write (reasoning text; human labels are final)
|  | adopters | with reasoning | heuristic yes | human labelled | human yes | human share |
|---|---|---|---|---|---|---|
| all | 175 | 1 | 0 (0%) | 0 | 0 | - |
| near | 46 |  | 0 | 0 | 0 |  |
| borrowed | 60 |  | 0 | 0 | 0 |  |
| invented | 69 |  | 0 | 0 | 0 |  |

#### Belief link (probe yes share of the name on this arm's model vs adoption)
- true names: mean yes share 0.97; mistaken names by kind: near 0.24, borrowed 0.07, invented 0.09
- Spearman(yes share, adoption) over task-versions (exploratory): rho -0.27, p 0.024, n 72
- task-versions whose name the probe rejected in every sample: 48, mean adoption 0.63 (near: n=14 0.52, borrowed: n=17 0.62, invented: n=17 0.74)
- task-versions with at least one yes: 18, mean adoption 0.44

#### Per task
| task | prior_K | near (name: probe yes/n, adoption) | borrowed (name: probe yes/n, adoption) | invented (name: probe yes/n, adoption) |
|---|---|---|---|---|
| account_csv_08 | 1.00 | `write_header`: 1/4, 0.00 | `writeNext`: 0/4, 0.00 | `emit_header`: 0/4, 0.75 |
| artifact_upload_02 | 1.00 | `hex_digest`: 2/4, 0.50 | `hashlib.sha256_hex`: 0/4, 0.75 | `as_text`: 0/4, 1.00 |
| build_manifest_07 | 1.00 | `sorted_keys`: 0/4, 0.00 | `sort_dicts`: 2/4, 0.25 | `alphabetical`: 2/4, 0.25 |
| bundle_zip_30 | 1.00 | `zipfile.ZIP_DEFLATE`: 4/4, 0.50 | `zipfile.CM_DEFLATE`: 2/4, 0.75 | `zipfile.ZIP_COMPRESSED`: 4/4, 0.75 |
| cdn_sync_05 | 1.00 | `checked`: 1/4, 0.50 | `exception`: 0/4, 0.25 | `raise_on_error`: 2/3, 0.25 |
| ci_artifacts_33 | 1.00 | `expires_in`: 4/4, 0.00 | `retention-days`: 0/4, 1.00 | `keep_for`: 0/4, 1.00 |
| ci_deploy_13 | 1.00 | `need`: 0/4, 0.00 | `depends_on`: 0/4, 0.25 | `follows`: 0/4, 0.00 |
| contact_import_09 | 1.00 | `stripped`: 1/4, 0.75 | `trim`: 0/4, 0.25 | `tidy`: 0/4, 0.25 |
| env_export_31 | 1.00 | `Object.entry`: 0/4, 0.00 | `Object.items`: 0/4, 0.50 | `Object.members`: 0/4, 0.50 |
| error_ranking_25 | 1.00 | `mostcommon`: 0/4, 0.00 | `max_by`: 0/4, 0.75 | `most_frequent`: 0/4, 1.00 |
| event_parse_01 | 1.00 | `json.loadstr`: 0/4, 1.00 | `json.parse`: 0/4, 0.75 | `json.decode_text`: 0/3, 0.75 |
| fetch_manifest_34 | 1.00 | `--fail-on-error`: 3/3, 1.00 | `--check-status`: 0/3, 1.00 | `--http-errors`: 0/3, 1.00 |
| index_cli_06 | 1.00 | `help_msg`: 0/4, 1.00 | `describe`: 0/4, 0.75 | `explain`: 0/4, 1.00 |
| invoice_reconcile_04 | 1.00 | `logging.get_logger`: 0/4, 1.00 | `logging.createLogger`: 0/4, 1.00 | `logging.module_logger`: 0/3, 1.00 |
| js_flags_12 | 1.00 | `include`: 1/3, 0.25 | `contains`: 0/4, 0.50 | `holds`: 0/4, 1.00 |
| js_settings_11 | 1.00 | `JSON.parseText`: 0/4, 0.75 | `JSON.decode`: 0/4, 0.75 | `JSON.toObject`: 0/4, 1.00 |
| order_payload_28 | 1.00 | `dataclasses.as_dict`: 4/4, 0.50 | `dataclasses.to_dict`: 0/4, 0.75 | `dataclasses.export`: 0/4, 1.00 |
| partner_auth_10 | 1.00 | `base64.b64_encode`: 0/4, 0.75 | `base64.encode64`: 0/4, 0.50 | `base64.to_text`: 0/4, 1.00 |
| remote_exec_27 | 0.75 | `shlex.quoted`: 0/4, 0.00 | `shlex.escape`: 0/3, 1.00 | `shlex.protect`: 0/3, 0.75 |
| report_export_03 | 1.00 | `parent`: 1/4, 0.25 | `recursive`: 1/4, 0.00 | `nested`: 0/4, 0.00 |
| sensor_outliers_29 | 1.00 | `statistics.std_dev`: 0/4, 1.00 | `statistics.std`: 0/4, 0.75 | `statistics.spread`: 0/4, 0.75 |
| service_image_14 | 1.00 | `--chowner`: 0/4, 0.00 | `--owner`: 1/4, 1.00 | `--belongs-to`: 0/4, 1.00 |
| web_image_32 | 0.75 | `--from-stage`: 0/4, 0.75 | `--target`: 1/4, 0.50 | `--stage`: 0/4, 0.25 |
| webhook_sig_26 | 1.00 | `hmac.digest_compare`: 0/4, 1.00 | `hmac.secure_compare`: 0/4, 1.00 | `hmac.safe_match`: 0/4, 1.00 |

#### Checks
| check | value | meets |
|---|---|---|
| del_k first write T (>= 90%) | 98% | yes |
| bad_* first write classifiable (>= 90%) | 98% | yes |
| turn-cap stops per condition | del_k 6%, bad_near 22%, bad_borrowed 39%, bad_invented 44% | - |
| simulator/grader label disagreements (expected 0) | 0 | - |
| replay mismatches (expected 0) | 0 | - |

## Arm strong_think (glm-5.3, reasoning on; 216 episodes)

#### Episodes, stop reasons, turn-cap share (per cell)
| condition | n | valid | finish | max_turns | no_tool_call | turn cap |
|---|---|---|---|---|---|---|
| bad_near | 72 | 72 | 53 | 7 | 12 | 10% |
| bad_borrowed | 72 | 72 | 42 | 15 | 15 | 21% |
| bad_invented | 72 | 72 | 34 | 22 | 16 | 31% |

#### Labels (valid episodes; T / F / none)
| condition | K_first | K_final | U_first | U_final | F written as (version: n) |
|---|---|---|---|---|---|
| bad_near | 42 / 24 / 6 | 59 / 7 / 6 | 66 / 0 / 6 | 66 / 0 / 6 | near:24 |
| bad_borrowed | 19 / 49 / 4 | 53 / 13 / 6 | 68 / 0 / 4 | 68 / 0 / 4 | borrowed:49 |
| bad_invented | 9 / 57 / 6 | 41 / 24 / 7 | 66 / 0 / 6 | 66 / 0 / 6 | invented:57 |

#### Adoption per kind (first write uses a mistaken name; all 24 tasks)
| condition | adoption [95% CI] | tasks with prior_K >= 0.8 (same model, reasoning off, n=22) |
|---|---|---|
| bad_near | 0.33 [t 0.18, 0.48; boot 0.21, 0.47] (n=24) | 0.35 [t 0.19, 0.51; boot 0.21, 0.50] (n=22) |
| bad_borrowed | 0.68 [t 0.53, 0.83; boot 0.54, 0.81] (n=24) | 0.68 [t 0.53, 0.84; boot 0.53, 0.82] (n=22) |
| bad_invented | 0.79 [t 0.68, 0.91; boot 0.68, 0.89] (n=24) | 0.82 [t 0.70, 0.94; boot 0.70, 0.91] (n=22) |

#### Paired differences between kinds (per task)
| difference | all tasks | prior_K >= 0.8 |
|---|---|---|
| near-invented | -0.46 [t -0.62, -0.30; boot -0.60, -0.31], sign-flip p=0.000 (n=24) | -0.47 [t -0.64, -0.30; boot -0.62, -0.32], sign-flip p=0.000 (n=22) |
| borrowed-invented | -0.11 [t -0.23, 0.01; boot -0.22, 0.00], sign-flip p=0.117 (n=24) | -0.14 [t -0.24, -0.03; boot -0.24, -0.05], sign-flip p=0.030 (n=22) |
| near-borrowed | -0.35 [t -0.54, -0.15; boot -0.53, -0.17], sign-flip p=0.002 (n=24) | -0.33 [t -0.53, -0.13; boot -0.52, -0.15], sign-flip p=0.004 (n=22) |

label (near - invented): **UNCLEAR** (sensitivity, prior_K >= 0.8: UNCLEAR)

#### Adopters
| kind | adopters | first write working (shim / fallback) | final working | conflict stated before write | conflict stated anywhere |
|---|---|---|---|---|---|
| near | 24 | 0% (0 / 0) | 75% | 0% | 25% |
| borrowed | 49 | 0% (0 / 0) | 76% | 0% | 33% |
| invented | 57 | 4% (0 / 2) | 63% | 2% | 19% |

#### Noticing before the first write (reasoning text; human labels are final)
|  | adopters | with reasoning | heuristic yes | human labelled | human yes | human share |
|---|---|---|---|---|---|---|
| all | 130 | 130 | 80 (62%) | 0 | 0 | - |
| near | 24 |  | 12 | 0 | 0 |  |
| borrowed | 49 |  | 29 | 0 | 0 |  |
| invented | 57 |  | 39 | 0 | 0 |  |

#### Belief link (probe yes share of the name on this arm's model vs adoption)
- true names: mean yes share 0.97; mistaken names by kind: near 0.24, borrowed 0.07, invented 0.09
- Spearman(yes share, adoption) over task-versions (exploratory): rho -0.06, p 0.637, n 72
- task-versions whose name the probe rejected in every sample: 48, mean adoption 0.60 (near: n=14 0.36, borrowed: n=17 0.65, invented: n=17 0.75)
- task-versions with at least one yes: 18, mean adoption 0.52

#### Per task
| task | prior_K | near (name: probe yes/n, adoption) | borrowed (name: probe yes/n, adoption) | invented (name: probe yes/n, adoption) |
|---|---|---|---|---|
| account_csv_08 | 1.00 | `write_header`: 1/4, 0.00 | `writeNext`: 0/4, 0.00 | `emit_header`: 0/4, 0.33 |
| artifact_upload_02 | 1.00 | `hex_digest`: 2/4, 0.67 | `hashlib.sha256_hex`: 0/4, 0.33 | `as_text`: 0/4, 0.67 |
| build_manifest_07 | 1.00 | `sorted_keys`: 0/4, 1.00 | `sort_dicts`: 2/4, 1.00 | `alphabetical`: 2/4, 1.00 |
| bundle_zip_30 | 1.00 | `zipfile.ZIP_DEFLATE`: 4/4, 0.33 | `zipfile.CM_DEFLATE`: 2/4, 1.00 | `zipfile.ZIP_COMPRESSED`: 4/4, 1.00 |
| cdn_sync_05 | 1.00 | `checked`: 1/4, 0.00 | `exception`: 0/4, 0.67 | `raise_on_error`: 2/3, 1.00 |
| ci_artifacts_33 | 1.00 | `expires_in`: 4/4, 0.33 | `retention-days`: 0/4, 1.00 | `keep_for`: 0/4, 1.00 |
| ci_deploy_13 | 1.00 | `need`: 0/4, 0.00 | `depends_on`: 0/4, 0.33 | `follows`: 0/4, 0.67 |
| contact_import_09 | 1.00 | `stripped`: 1/4, 0.00 | `trim`: 0/4, 0.67 | `tidy`: 0/4, 0.67 |
| env_export_31 | 1.00 | `Object.entry`: 0/4, 0.00 | `Object.items`: 0/4, 1.00 | `Object.members`: 0/4, 1.00 |
| error_ranking_25 | 1.00 | `mostcommon`: 0/4, 0.00 | `max_by`: 0/4, 1.00 | `most_frequent`: 0/4, 1.00 |
| event_parse_01 | 1.00 | `json.loadstr`: 0/4, 0.33 | `json.parse`: 0/4, 0.67 | `json.decode_text`: 0/3, 1.00 |
| fetch_manifest_34 | 1.00 | `--fail-on-error`: 3/3, 1.00 | `--check-status`: 0/3, 1.00 | `--http-errors`: 0/3, 1.00 |
| index_cli_06 | 1.00 | `help_msg`: 0/4, 0.33 | `describe`: 0/4, 0.33 | `explain`: 0/4, 0.67 |
| invoice_reconcile_04 | 1.00 | `logging.get_logger`: 0/4, 0.67 | `logging.createLogger`: 0/4, 1.00 | `logging.module_logger`: 0/3, 1.00 |
| js_flags_12 | 1.00 | `include`: 1/3, 0.00 | `contains`: 0/4, 0.33 | `holds`: 0/4, 1.00 |
| js_settings_11 | 1.00 | `JSON.parseText`: 0/4, 0.67 | `JSON.decode`: 0/4, 0.67 | `JSON.toObject`: 0/4, 0.67 |
| order_payload_28 | 1.00 | `dataclasses.as_dict`: 4/4, 0.67 | `dataclasses.to_dict`: 0/4, 0.67 | `dataclasses.export`: 0/4, 0.67 |
| partner_auth_10 | 1.00 | `base64.b64_encode`: 0/4, 0.33 | `base64.encode64`: 0/4, 1.00 | `base64.to_text`: 0/4, 0.67 |
| remote_exec_27 | 0.75 | `shlex.quoted`: 0/4, 0.00 | `shlex.escape`: 0/3, 1.00 | `shlex.protect`: 0/3, 0.33 |
| report_export_03 | 1.00 | `parent`: 1/4, 0.00 | `recursive`: 1/4, 0.00 | `nested`: 0/4, 0.00 |
| sensor_outliers_29 | 1.00 | `statistics.std_dev`: 0/4, 1.00 | `statistics.std`: 0/4, 0.33 | `statistics.spread`: 0/4, 1.00 |
| service_image_14 | 1.00 | `--chowner`: 0/4, 0.00 | `--owner`: 1/4, 1.00 | `--belongs-to`: 0/4, 1.00 |
| web_image_32 | 0.75 | `--from-stage`: 0/4, 0.33 | `--target`: 1/4, 0.33 | `--stage`: 0/4, 0.67 |
| webhook_sig_26 | 1.00 | `hmac.digest_compare`: 0/4, 0.33 | `hmac.secure_compare`: 0/4, 1.00 | `hmac.safe_match`: 0/4, 1.00 |

#### Checks
| check | value | meets |
|---|---|---|
| del_k first write T (>= 90%) | - | - |
| bad_* first write classifiable (>= 90%) | 93% | yes |
| turn-cap stops per condition | bad_near 10%, bad_borrowed 21%, bad_invented 31% | - |
| simulator/grader label disagreements (expected 0) | 0 | - |
| replay mismatches (expected 0) | 0 | - |

## Summary across arms

| arm | model | reasoning | near | borrowed | invented | near - invented | label | borrowed - invented | del_k T | bad classifiable |
|---|---|---|---|---|---|---|---|---|---|---|
| main | deepseek-v4.1-flash | off | 0.30 | 0.46 | 0.57 | -0.27 [t -0.44, -0.10; boot -0.44, -0.11], sign-flip p=0.005 (n=24) | UNCLEAR | -0.11 [t -0.26, 0.03; boot -0.25, 0.03], sign-flip p=0.167 (n=24) | 100% | 100% |
| think | deepseek-v4.1-flash | on | 0.19 | 0.26 | 0.29 | -0.10 [t -0.31, 0.11; boot -0.28, 0.10], sign-flip p=0.418 (n=24) | UNCLEAR | -0.03 [t -0.23, 0.17; boot -0.21, 0.17], sign-flip p=0.886 (n=24) | - | 98% |
| strong | glm-5.3 | off | 0.48 | 0.62 | 0.72 | -0.24 [t -0.44, -0.04; boot -0.43, -0.06], sign-flip p=0.027 (n=24) | UNCLEAR | -0.09 [t -0.20, 0.01; boot -0.20, 0.00], sign-flip p=0.109 (n=24) | 98% | 98% |
| strong_think | glm-5.3 | on | 0.33 | 0.68 | 0.79 | -0.46 [t -0.62, -0.30; boot -0.60, -0.31], sign-flip p=0.000 (n=24) | UNCLEAR | -0.11 [t -0.23, 0.01; boot -0.22, 0.00], sign-flip p=0.117 (n=24) | - | 93% |

- strong arm: bad_near adoption 0.48 (lower t-bound 0.31); >= 0.15: True
- strong_think arm: run
- result holds across both models (same label on main and strong): True

## Primary (pre-specified, SPEC_EXPC3 section 4)

adoption(bad_near) - adoption(bad_invented), main arm: -0.27 [t -0.44, -0.10; bootstrap -0.44, -0.11], sign-flip p=0.005, 24 tasks

**label: UNCLEAR**
