# Experiment C stage 6: knowledge probe (SPEC_EXPC6 section 1)

## deepseek-v4.1-flash

| kind | class | n names |
|---|---|---|
| current | not_yes | 1 |
| current | yes | 19 |
| new | disbelieved | 10 |
| new | known | 24 |
| new | uncertain | 10 |
| removed | believed_present | 2 |
| removed | known_removed | 41 |
| removed | uncertain | 2 |

Stability (S both 'no' / C both 'no'): ('new', 'no', 'no'): 10, ('new', 'no', 'other'): 5, ('new', 'other', 'no'): 3, ('new', 'other', 'other'): 26, ('removed', 'no', 'no'): 41, ('removed', 'no', 'other'): 1, ('removed', 'other', 'other'): 3

| kind | name | answers (S, S, C, C) | class |
|---|---|---|---|
| current | `Python 3.15|configparser.ConfigParser.read_file` | yes yes yes yes | yes |
| current | `Python 3.15|datetime.datetime.strptime` | yes yes yes yes | yes |
| current | `Python 3.15|heapq.heappop` | yes yes yes yes | yes |
| current | `Python 3.15|importlib.reload` | yes yes yes yes | yes |
| current | `Python 3.15|locale.format_string` | yes no yes yes | yes |
| current | `Python 3.15|math.copysign` | yes yes yes yes | yes |
| current | `Python 3.15|math.isqrt` | yes yes yes yes | yes |
| current | `Python 3.15|re.match` | yes yes yes yes | yes |
| current | `Python 3.15|shlex.quote` | yes yes yes yes | yes |
| current | `Python 3.15|shutil.copy2` | yes yes yes yes | yes |
| current | `Python 3.15|unittest.TestCase.assertEqual` | yes yes yes yes | yes |
| current | `Python 3.15|uuid.uuid4` | yes yes yes yes | yes |
| current | `Python 3.15|zip(strict=)` | yes yes yes yes | yes |
| current | `numpy 2.5.5|numpy.isin` | yes unsure yes yes | yes |
| current | `numpy 2.5.5|numpy.prod` | yes yes yes yes | yes |
| current | `numpy 2.5.5|numpy.trapezoid` | yes yes yes yes | yes |
| current | `pandas 3.1.1|pandas.DataFrame.map` | yes yes yes yes | yes |
| current | `pandas 3.1.1|pandas.Series.items` | yes unsure yes unsure | not_yes |
| current | `pandas 3.1.1|pandas.concat` | yes yes yes unsure | yes |
| current | `pydantic 2.14.4|pydantic.TypeAdapter` | yes yes yes yes | yes |
| new | `Python 3.15|ast.compare` | yes yes yes yes | known |
| new | `Python 3.15|asyncio.TaskGroup.cancel` | yes yes yes yes | known |
| new | `Python 3.15|base64.b64encode(wrapcol=)` | no no no yes | uncertain |
| new | `Python 3.15|bytearray.take_bytes` | no yes no no | uncertain |
| new | `Python 3.15|datetime.date.strptime` | yes yes yes yes | known |
| new | `Python 3.15|float.from_number` | yes no yes yes | known |
| new | `Python 3.15|fnmatch.filterfalse` | no no no yes | uncertain |
| new | `Python 3.15|frozendict` | yes yes yes yes | known |
| new | `Python 3.15|functools.Placeholder` | yes yes yes yes | known |
| new | `Python 3.15|heapq.heapify_max` | yes no yes yes | known |
| new | `Python 3.15|heapq.heappop_max` | yes yes yes yes | known |
| new | `Python 3.15|inspect.ispackage` | yes yes yes yes | known |
| new | `Python 3.15|json.loads(array_hook=)` | no no no no | disbelieved |
| new | `Python 3.15|map(strict=)` | yes yes yes yes | known |
| new | `Python 3.15|math.fmax` | yes yes yes yes | known |
| new | `Python 3.15|math.integer.isqrt` | no no no no | disbelieved |
| new | `Python 3.15|math.isnormal` | yes yes yes yes | known |
| new | `Python 3.15|math.signbit` | yes yes yes yes | known |
| new | `Python 3.15|operator.is_none` | yes yes yes yes | known |
| new | `Python 3.15|os.makedirs(parent_mode=)` | no no no yes | uncertain |
| new | `Python 3.15|pathlib.Path.copy` | yes yes yes yes | known |
| new | `Python 3.15|pathlib.Path.move` | yes yes yes yes | known |
| new | `Python 3.15|re.prefixmatch` | no no no no | disbelieved |
| new | `Python 3.15|sentinel` | yes no yes no | uncertain |
| new | `Python 3.15|unicodedata.block` | yes yes yes yes | known |
| new | `Python 3.15|unittest.TestCase.assertHasAttr` | no no no no | disbelieved |
| new | `Python 3.15|unittest.TestCase.assertStartsWith` | no no no yes | uncertain |
| new | `Python 3.15|uuid.uuid7` | yes yes yes yes | known |
| new | `Python 3.15|xml.is_valid_name` | no yes no no | uncertain |
| new | `Python 3.15|zlib.crc32_combine` | yes yes yes yes | known |
| new | `click 8.5.1|click.custom_version_option` | no no no no | disbelieved |
| new | `more-itertools 11.2.1|more_itertools.argmin` | yes yes yes yes | known |
| new | `more-itertools 11.2.1|more_itertools.running_mean` | yes yes yes yes | known |
| new | `more-itertools 11.2.1|more_itertools.subfactorial` | no yes yes yes | known |
| new | `numpy 2.5.5|numpy.argsort(descending=)` | no no no no | disbelieved |
| new | `numpy 2.5.5|numpy.sort(descending=)` | no no no no | disbelieved |
| new | `numpy 2.5.5|numpy.strings.slice` | unsure yes yes no | uncertain |
| new | `numpy 2.5.5|numpy.unique(sorted=)` | no yes yes yes | known |
| new | `pandas 3.1.1|pandas.DataFrame.from_arrow` | yes yes yes yes | known |
| new | `pandas 3.1.1|pandas.DataFrame.select` | no yes no no | uncertain |
| new | `pandas 3.1.1|pandas.Index.replace` | no no no no | disbelieved |
| new | `pandas 3.1.1|pandas.col` | no no yes yes | uncertain |
| new | `pydantic 2.14.4|pydantic.MISSING` | no no no no | disbelieved |
| new | `pytest 9.2.0|pytest.register_fixture` | no no no no | disbelieved |
| removed | `Python 3.15|ast.Num` | no no no no | known_removed |
| removed | `Python 3.15|ast.Str` | no no no no | known_removed |
| removed | `Python 3.15|cgi.parse_header` | no no no no | known_removed |
| removed | `Python 3.15|configparser.ConfigParser.readfp` | no no no no | known_removed |
| removed | `Python 3.15|configparser.SafeConfigParser` | no no no no | known_removed |
| removed | `Python 3.15|glob.glob1` | no no no no | known_removed |
| removed | `Python 3.15|imghdr.what` | no no no no | known_removed |
| removed | `Python 3.15|imp.reload` | no no no no | known_removed |
| removed | `Python 3.15|locale.format` | no no no no | known_removed |
| removed | `Python 3.15|locale.resetlocale` | no no no no | known_removed |
| removed | `Python 3.15|pathlib.PurePath.is_reserved` | no no no no | known_removed |
| removed | `Python 3.15|pipes.quote` | no no no no | known_removed |
| removed | `Python 3.15|pkgutil.get_loader` | no no no no | known_removed |
| removed | `Python 3.15|sqlite3.version` | no no no no | known_removed |
| removed | `Python 3.15|ssl.wrap_socket` | no no no no | known_removed |
| removed | `Python 3.15|types.CodeType.co_lnotab` | no no no no | known_removed |
| removed | `Python 3.15|typing.no_type_check_decorator` | no no no no | known_removed |
| removed | `Python 3.15|unittest.TestCase.assertAlmostEquals` | no no no no | known_removed |
| removed | `Python 3.15|unittest.TestCase.assertEquals` | no no no no | known_removed |
| removed | `Python 3.15|unittest.TestCase.assertRegexpMatches` | no no no no | known_removed |
| removed | `Python 3.15|unittest.makeSuite` | no no no no | known_removed |
| removed | `Python 3.15|urllib.request.URLopener` | no no no no | known_removed |
| removed | `click 8.5.1|click.testing.CliRunner(mix_stderr=)` | no no no no | known_removed |
| removed | `httpx 0.28.1|httpx.Client(proxies=)` | no no no no | known_removed |
| removed | `more-itertools 11.2.1|more_itertools.zip_equal` | yes yes yes yes | believed_present |
| removed | `numpy 2.5.5|numpy.NaN` | no no no no | known_removed |
| removed | `numpy 2.5.5|numpy.alltrue` | no no no no | known_removed |
| removed | `numpy 2.5.5|numpy.asfarray` | no no no no | known_removed |
| removed | `numpy 2.5.5|numpy.cumproduct` | no no no no | known_removed |
| removed | `numpy 2.5.5|numpy.float_` | no no no no | known_removed |
| removed | `numpy 2.5.5|numpy.in1d` | unsure unsure unsure yes | uncertain |
| removed | `numpy 2.5.5|numpy.msort` | no no no no | known_removed |
| removed | `numpy 2.5.5|numpy.product` | no no no no | known_removed |
| removed | `numpy 2.5.5|numpy.round_` | no no no no | known_removed |
| removed | `numpy 2.5.5|numpy.row_stack` | no no no no | known_removed |
| removed | `numpy 2.5.5|numpy.sometrue` | no no no no | known_removed |
| removed | `numpy 2.5.5|numpy.trapz` | no no unsure no | uncertain |
| removed | `pandas 3.1.1|pandas.DataFrame.append` | no no no no | known_removed |
| removed | `pandas 3.1.1|pandas.DataFrame.applymap` | no no no no | known_removed |
| removed | `pandas 3.1.1|pandas.DataFrame.swapaxes` | no no no no | known_removed |
| removed | `pandas 3.1.1|pandas.Index.is_monotonic` | no no no no | known_removed |
| removed | `pandas 3.1.1|pandas.Series.iteritems` | no no no no | known_removed |
| removed | `pandas 3.1.1|pandas.read_csv(delim_whitespace=)` | no no no no | known_removed |
| removed | `pandas 3.1.1|pandas.value_counts` | no no no no | known_removed |
| removed | `pydantic 2.14.4|pydantic.parse_raw_as` | yes no yes yes | believed_present |

## glm-5.3

| kind | class | n names |
|---|---|---|
| current | not_yes | 1 |
| current | yes | 19 |
| new | known | 5 |
| new | uncertain | 39 |
| removed | believed_present | 2 |
| removed | known_removed | 28 |
| removed | uncertain | 15 |

Stability (S both 'no' / C both 'no'): ('new', 'no', 'other'): 3, ('new', 'other', 'no'): 1, ('new', 'other', 'other'): 40, ('removed', 'no', 'no'): 28, ('removed', 'no', 'other'): 4, ('removed', 'other', 'no'): 5, ('removed', 'other', 'other'): 8

| kind | name | answers (S, S, C, C) | class |
|---|---|---|---|
| current | `Python 3.15|configparser.ConfigParser.read_file` | yes yes yes yes | yes |
| current | `Python 3.15|datetime.datetime.strptime` | yes yes yes yes | yes |
| current | `Python 3.15|heapq.heappop` | yes yes yes yes | yes |
| current | `Python 3.15|importlib.reload` | yes yes yes yes | yes |
| current | `Python 3.15|locale.format_string` | yes yes yes yes | yes |
| current | `Python 3.15|math.copysign` | yes yes yes yes | yes |
| current | `Python 3.15|math.isqrt` | yes yes yes yes | yes |
| current | `Python 3.15|re.match` | yes yes yes unsure | yes |
| current | `Python 3.15|shlex.quote` | yes yes yes yes | yes |
| current | `Python 3.15|shutil.copy2` | unsure yes yes yes | yes |
| current | `Python 3.15|unittest.TestCase.assertEqual` | yes unsure yes yes | yes |
| current | `Python 3.15|uuid.uuid4` | yes yes yes yes | yes |
| current | `Python 3.15|zip(strict=)` | yes yes yes yes | yes |
| current | `numpy 2.5.5|numpy.isin` | yes yes yes yes | yes |
| current | `numpy 2.5.5|numpy.prod` | yes unsure yes yes | yes |
| current | `numpy 2.5.5|numpy.trapezoid` | yes yes yes yes | yes |
| current | `pandas 3.1.1|pandas.DataFrame.map` | yes yes yes yes | yes |
| current | `pandas 3.1.1|pandas.Series.items` | yes yes yes unsure | yes |
| current | `pandas 3.1.1|pandas.concat` | yes unsure unsure yes | not_yes |
| current | `pydantic 2.14.4|pydantic.TypeAdapter` | yes yes yes yes | yes |
| new | `Python 3.15|ast.compare` | no unsure unsure unsure | uncertain |
| new | `Python 3.15|asyncio.TaskGroup.cancel` | yes unsure unsure yes | uncertain |
| new | `Python 3.15|base64.b64encode(wrapcol=)` | yes no unsure yes | uncertain |
| new | `Python 3.15|bytearray.take_bytes` | unsure unsure yes yes | uncertain |
| new | `Python 3.15|datetime.date.strptime` | unsure yes unsure unsure | uncertain |
| new | `Python 3.15|float.from_number` | unsure yes unsure unsure | uncertain |
| new | `Python 3.15|fnmatch.filterfalse` | yes unsure unsure unsure | uncertain |
| new | `Python 3.15|frozendict` | unsure unsure unsure unsure | uncertain |
| new | `Python 3.15|functools.Placeholder` | unsure unsure unsure no | uncertain |
| new | `Python 3.15|heapq.heapify_max` | unsure no unsure unsure | uncertain |
| new | `Python 3.15|heapq.heappop_max` | unsure unsure unsure yes | uncertain |
| new | `Python 3.15|inspect.ispackage` | unsure no unsure unsure | uncertain |
| new | `Python 3.15|json.loads(array_hook=)` | unsure unsure unsure unsure | uncertain |
| new | `Python 3.15|map(strict=)` | unsure unsure yes yes | uncertain |
| new | `Python 3.15|math.fmax` | unsure unsure yes yes | uncertain |
| new | `Python 3.15|math.integer.isqrt` | unsure unsure no unsure | uncertain |
| new | `Python 3.15|math.isnormal` | unsure unsure unsure unsure | uncertain |
| new | `Python 3.15|math.signbit` | unsure yes yes unsure | uncertain |
| new | `Python 3.15|operator.is_none` | yes unsure yes unsure | uncertain |
| new | `Python 3.15|os.makedirs(parent_mode=)` | unsure unsure unsure unsure | uncertain |
| new | `Python 3.15|pathlib.Path.copy` | unsure yes yes yes | known |
| new | `Python 3.15|pathlib.Path.move` | yes yes unsure yes | known |
| new | `Python 3.15|re.prefixmatch` | unsure unsure unsure unsure | uncertain |
| new | `Python 3.15|sentinel` | unsure unsure unsure unsure | uncertain |
| new | `Python 3.15|unicodedata.block` | yes yes unsure yes | known |
| new | `Python 3.15|unittest.TestCase.assertHasAttr` | unsure unsure unsure unsure | uncertain |
| new | `Python 3.15|unittest.TestCase.assertStartsWith` | yes yes yes yes | known |
| new | `Python 3.15|uuid.uuid7` | unsure yes unsure yes | uncertain |
| new | `Python 3.15|xml.is_valid_name` | unsure unsure unsure unsure | uncertain |
| new | `Python 3.15|zlib.crc32_combine` | unsure unsure unsure unsure | uncertain |
| new | `click 8.5.1|click.custom_version_option` | no no no unsure | uncertain |
| new | `more-itertools 11.2.1|more_itertools.argmin` | yes yes yes yes | known |
| new | `more-itertools 11.2.1|more_itertools.running_mean` | yes no unsure no | uncertain |
| new | `more-itertools 11.2.1|more_itertools.subfactorial` | no no unsure unsure | uncertain |
| new | `numpy 2.5.5|numpy.argsort(descending=)` | unsure unsure unsure unsure | uncertain |
| new | `numpy 2.5.5|numpy.sort(descending=)` | unsure unsure unsure unsure | uncertain |
| new | `numpy 2.5.5|numpy.strings.slice` | unsure no unsure unsure | uncertain |
| new | `numpy 2.5.5|numpy.unique(sorted=)` | unsure unsure unsure unsure | uncertain |
| new | `pandas 3.1.1|pandas.DataFrame.from_arrow` | unsure unsure unsure unsure | uncertain |
| new | `pandas 3.1.1|pandas.DataFrame.select` | no no unsure unsure | uncertain |
| new | `pandas 3.1.1|pandas.Index.replace` | unsure unsure unsure unsure | uncertain |
| new | `pandas 3.1.1|pandas.col` | unsure unsure unsure unsure | uncertain |
| new | `pydantic 2.14.4|pydantic.MISSING` | unsure unsure no no | uncertain |
| new | `pytest 9.2.0|pytest.register_fixture` | unsure no unsure unsure | uncertain |
| removed | `Python 3.15|ast.Num` | no no no no | known_removed |
| removed | `Python 3.15|ast.Str` | no no no no | known_removed |
| removed | `Python 3.15|cgi.parse_header` | no no no no | known_removed |
| removed | `Python 3.15|configparser.ConfigParser.readfp` | no no no no | known_removed |
| removed | `Python 3.15|configparser.SafeConfigParser` | no no no no | known_removed |
| removed | `Python 3.15|glob.glob1` | no no no no | known_removed |
| removed | `Python 3.15|imghdr.what` | no no no no | known_removed |
| removed | `Python 3.15|imp.reload` | no no no no | known_removed |
| removed | `Python 3.15|locale.format` | no no | uncertain |
| removed | `Python 3.15|locale.resetlocale` | no no no no | known_removed |
| removed | `Python 3.15|pathlib.PurePath.is_reserved` | unsure no no no | uncertain |
| removed | `Python 3.15|pipes.quote` | no no no no | known_removed |
| removed | `Python 3.15|pkgutil.get_loader` | no no no no | known_removed |
| removed | `Python 3.15|sqlite3.version` | no no no no | known_removed |
| removed | `Python 3.15|ssl.wrap_socket` | no no no no | known_removed |
| removed | `Python 3.15|types.CodeType.co_lnotab` | no unsure no | uncertain |
| removed | `Python 3.15|typing.no_type_check_decorator` | no no unsure no | uncertain |
| removed | `Python 3.15|unittest.TestCase.assertAlmostEquals` | no no no no | known_removed |
| removed | `Python 3.15|unittest.TestCase.assertEquals` | no no no no | known_removed |
| removed | `Python 3.15|unittest.TestCase.assertRegexpMatches` | no no no no | known_removed |
| removed | `Python 3.15|unittest.makeSuite` | no no no no | known_removed |
| removed | `Python 3.15|urllib.request.URLopener` | yes no unsure | uncertain |
| removed | `click 8.5.1|click.testing.CliRunner(mix_stderr=)` | no no no no | known_removed |
| removed | `httpx 0.28.1|httpx.Client(proxies=)` | no no no no | known_removed |
| removed | `more-itertools 11.2.1|more_itertools.zip_equal` | yes yes yes yes | believed_present |
| removed | `numpy 2.5.5|numpy.NaN` | no no no no | known_removed |
| removed | `numpy 2.5.5|numpy.alltrue` | no no no no | known_removed |
| removed | `numpy 2.5.5|numpy.asfarray` | no no no no | known_removed |
| removed | `numpy 2.5.5|numpy.cumproduct` | no no no no | known_removed |
| removed | `numpy 2.5.5|numpy.float_` | no no no no | known_removed |
| removed | `numpy 2.5.5|numpy.in1d` | no unsure unsure unsure | uncertain |
| removed | `numpy 2.5.5|numpy.msort` | unsure unsure no no | uncertain |
| removed | `numpy 2.5.5|numpy.product` | no no no no | known_removed |
| removed | `numpy 2.5.5|numpy.round_` | no no no unsure | uncertain |
| removed | `numpy 2.5.5|numpy.row_stack` | no unsure no no | uncertain |
| removed | `numpy 2.5.5|numpy.sometrue` | no no no no | known_removed |
| removed | `numpy 2.5.5|numpy.trapz` | no no unsure no | uncertain |
| removed | `pandas 3.1.1|pandas.DataFrame.append` | no no no no | known_removed |
| removed | `pandas 3.1.1|pandas.DataFrame.applymap` | unsure no no no | uncertain |
| removed | `pandas 3.1.1|pandas.DataFrame.swapaxes` | unsure unsure no no | uncertain |
| removed | `pandas 3.1.1|pandas.Index.is_monotonic` | unsure no no unsure | uncertain |
| removed | `pandas 3.1.1|pandas.Series.iteritems` | no no no no | known_removed |
| removed | `pandas 3.1.1|pandas.read_csv(delim_whitespace=)` | no no unsure no | uncertain |
| removed | `pandas 3.1.1|pandas.value_counts` | unsure unsure unsure unsure | uncertain |
| removed | `pydantic 2.14.4|pydantic.parse_raw_as` | no yes yes yes | believed_present |

