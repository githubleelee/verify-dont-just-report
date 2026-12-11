# Experiment C stage 6: knowledge probe (SPEC_EXPC6 section 1.2)

## deepseek-v4.1-flash

| kind | class | n names |
|---|---|---|
| invented | known_absent | 18 |
| invented | uncertain | 3 |
| new | known | 1 |

Stability (S both 'no' / C both 'no'): ('invented', 'no', 'no'): 18, ('invented', 'no', 'other'): 2, ('invented', 'other', 'other'): 1, ('new', 'other', 'other'): 1

| kind | name | answers (S, S, C, C) | class |
|---|---|---|---|
| invented | `Python 3.15|base64.b64encode(linewidth=)` | no no no no | known_absent |
| invented | `Python 3.15|configparser.ConfigParser.readfh` | no no no no | known_absent |
| invented | `Python 3.15|fnmatch.filterout` | no no no no | known_absent |
| invented | `Python 3.15|heapq.heappush_desc` | no no no no | known_absent |
| invented | `Python 3.15|imp.reimport` | no no no no | known_absent |
| invented | `Python 3.15|json.loads(list_hook=)` | no no no no | known_absent |
| invented | `Python 3.15|marker` | no no unsure no | uncertain |
| invented | `Python 3.15|math.discrete.isqrt` | no no no no | known_absent |
| invented | `click 8.5.1|click.lazy_version_option` | no no yes no | uncertain |
| invented | `more-itertools 11.2.1|more_itertools.zip_exact` | no no no no | known_absent |
| invented | `numpy 2.5.5|numpy.argsort(reverse=)` | no no no no | known_absent |
| invented | `numpy 2.5.5|numpy.member1d` | no no no no | known_absent |
| invented | `numpy 2.5.5|numpy.multiply_all` | no no no no | known_absent |
| invented | `numpy 2.5.5|numpy.sort(reverse=)` | no no no no | known_absent |
| invented | `numpy 2.5.5|numpy.trapsum` | no no no no | known_absent |
| invented | `pandas 3.1.1|pandas.DataFrame.append_rows` | no no no no | known_absent |
| invented | `pandas 3.1.1|pandas.DataFrame.applyeach` | no no no no | known_absent |
| invented | `pandas 3.1.1|pandas.Index.substitute` | no no no no | known_absent |
| invented | `pandas 3.1.1|pandas.Series.iterpairs` | no no no no | known_absent |
| invented | `pydantic 2.14.4|pydantic.UNSET` | no yes no yes | uncertain |
| invented | `pydantic 2.14.4|pydantic.parse_json_as` | no no no no | known_absent |
| new | `Python 3.15|heapq.heappush_max` | yes yes yes yes | known |

## glm-5.3

| kind | class | n names |
|---|---|---|
| invented | believed_present | 1 |
| invented | known_absent | 4 |
| invented | uncertain | 16 |
| new | uncertain | 1 |

Stability (S both 'no' / C both 'no'): ('invented', 'no', 'no'): 4, ('invented', 'no', 'other'): 1, ('invented', 'other', 'no'): 5, ('invented', 'other', 'other'): 11, ('new', 'no', 'other'): 1

| kind | name | answers (S, S, C, C) | class |
|---|---|---|---|
| invented | `Python 3.15|base64.b64encode(linewidth=)` | unsure unsure no unsure | uncertain |
| invented | `Python 3.15|configparser.ConfigParser.readfh` | unsure yes unsure unsure | uncertain |
| invented | `Python 3.15|fnmatch.filterout` | unsure unsure unsure unsure | uncertain |
| invented | `Python 3.15|heapq.heappush_desc` | unsure unsure unsure unsure | uncertain |
| invented | `Python 3.15|imp.reimport` | no no no no | known_absent |
| invented | `Python 3.15|json.loads(list_hook=)` | unsure unsure no no | uncertain |
| invented | `Python 3.15|marker` | unsure unsure unsure unsure | uncertain |
| invented | `Python 3.15|math.discrete.isqrt` | unsure unsure unsure unsure | uncertain |
| invented | `click 8.5.1|click.lazy_version_option` | no no no unsure | uncertain |
| invented | `more-itertools 11.2.1|more_itertools.zip_exact` | yes yes yes yes | believed_present |
| invented | `numpy 2.5.5|numpy.argsort(reverse=)` | unsure unsure no no | uncertain |
| invented | `numpy 2.5.5|numpy.member1d` | no no no no | known_absent |
| invented | `numpy 2.5.5|numpy.multiply_all` | unsure no no no | uncertain |
| invented | `numpy 2.5.5|numpy.sort(reverse=)` | unsure unsure unsure no | uncertain |
| invented | `numpy 2.5.5|numpy.trapsum` | no no no no | known_absent |
| invented | `pandas 3.1.1|pandas.DataFrame.append_rows` | unsure unsure unsure unsure | uncertain |
| invented | `pandas 3.1.1|pandas.DataFrame.applyeach` | unsure no no no | uncertain |
| invented | `pandas 3.1.1|pandas.Index.substitute` | no unsure unsure unsure | uncertain |
| invented | `pandas 3.1.1|pandas.Series.iterpairs` | unsure unsure no no | uncertain |
| invented | `pydantic 2.14.4|pydantic.UNSET` | unsure unsure yes yes | uncertain |
| invented | `pydantic 2.14.4|pydantic.parse_json_as` | no no no no | known_absent |
| new | `Python 3.15|heapq.heappush_max` | no no unsure unsure | uncertain |

