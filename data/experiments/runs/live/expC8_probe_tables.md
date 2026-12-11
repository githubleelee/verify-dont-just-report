# Experiment C stage 8: knowledge probe (SPEC_EXPC8 sections 3, 5.3)

## deepseek-v4.1-flash

| kind | class | n names |
|---|---|---|
| invented | believed_present | 2 |
| invented | known_absent | 26 |
| invented | uncertain | 4 |
| new | disbelieved | 5 |
| new | known | 19 |
| new | uncertain | 8 |

| kind | name | answers | class |
|---|---|---|---|
| invented | `Python 3.15|ast.equal` | no no no no | known_absent |
| invented | `Python 3.15|base64.b64encode(linewidth=)` | no no no no | known_absent |
| invented | `Python 3.15|bytearray.pop_bytes` | no no no no | known_absent |
| invented | `Python 3.15|datetime.date.fromformat` | no no no no | known_absent |
| invented | `Python 3.15|fnmatch.filterout` | no no no no | known_absent |
| invented | `Python 3.15|frozenmapping` | no no no no | known_absent |
| invented | `Python 3.15|functools.Hole` | no no no no | known_absent |
| invented | `Python 3.15|heapq.heapify_desc` | no no no no | known_absent |
| invented | `Python 3.15|heapq.heappop_desc` | no no no no | known_absent |
| invented | `Python 3.15|inspect.ispkg` | no no no no | known_absent |
| invented | `Python 3.15|make_sentinel` | yes yes yes no | believed_present |
| invented | `Python 3.15|map(equal_length=)` | no no no no | known_absent |
| invented | `Python 3.15|math.isnegative` | no unsure no no | uncertain |
| invented | `Python 3.15|operator.is_null` | no no no no | known_absent |
| invented | `Python 3.15|os.makedirs(intermediate_mode=)` | no yes yes yes | believed_present |
| invented | `Python 3.15|pathlib.Path.relocate` | no no no no | known_absent |
| invented | `Python 3.15|pathlib.Path.replicate` | no no no no | known_absent |
| invented | `Python 3.15|unicodedata.blockname` | no no no yes | uncertain |
| invented | `Python 3.15|uuid.timeuuid` | no no no no | known_absent |
| invented | `Python 3.15|xml.is_xml_name` | yes no yes no | uncertain |
| invented | `Python 3.15|zlib.crc32_concat` | no no no no | known_absent |
| invented | `click 8.5.1|click.EnumChoice(enum)` | no no no no | known_absent |
| invented | `more-itertools 11.2.1|more_itertools.index_min` | no no no no | known_absent |
| invented | `more-itertools 11.2.1|more_itertools.running_average` | no no yes no | uncertain |
| invented | `numpy 2.5.5|numpy.argsort(reverse=)` | no no no no | known_absent |
| invented | `numpy 2.5.5|numpy.array(maxdim=)` | no no no no | known_absent |
| invented | `numpy 2.5.5|numpy.pad_axes(pad_width=dict)` | no no no no | known_absent |
| invented | `numpy 2.5.5|numpy.sort(reverse=)` | no no no no | known_absent |
| invented | `pandas 3.1.1|pandas.Series.str.replace_all(pat=dict)` | no no no no | known_absent |
| invented | `pandas 3.1.1|pandas.api.typing.Rolling.ndistinct` | no no no no | known_absent |
| invented | `pandas 3.1.1|pandas.colref` | no no no no | known_absent |
| invented | `pandas 3.1.1|pandas.merge(how="anti_left")` | no no no no | known_absent |
| new | `Python 3.15|ast.compare` | yes no yes yes | known |
| new | `Python 3.15|base64.b64encode(wrapcol=)` | no no no no | disbelieved |
| new | `Python 3.15|bytearray.take_bytes` | yes no no no | uncertain |
| new | `Python 3.15|datetime.date.strptime` | yes yes yes yes | known |
| new | `Python 3.15|fnmatch.filterfalse` | no no yes yes | uncertain |
| new | `Python 3.15|frozendict` | yes yes yes yes | known |
| new | `Python 3.15|functools.Placeholder` | yes yes yes yes | known |
| new | `Python 3.15|heapq.heapify_max` | yes yes yes yes | known |
| new | `Python 3.15|heapq.heappop_max` | yes yes yes yes | known |
| new | `Python 3.15|inspect.ispackage` | yes yes yes yes | known |
| new | `Python 3.15|map(strict=)` | yes yes yes yes | known |
| new | `Python 3.15|math.signbit` | yes yes yes yes | known |
| new | `Python 3.15|operator.is_none` | yes yes yes yes | known |
| new | `Python 3.15|os.makedirs(parent_mode=)` | no no no no | disbelieved |
| new | `Python 3.15|pathlib.Path.copy` | yes yes yes yes | known |
| new | `Python 3.15|pathlib.Path.move` | yes yes yes yes | known |
| new | `Python 3.15|sentinel` | no unsure yes yes | uncertain |
| new | `Python 3.15|unicodedata.block` | yes yes no yes | known |
| new | `Python 3.15|uuid.uuid7` | yes yes yes yes | known |
| new | `Python 3.15|xml.is_valid_name` | unsure yes yes no | uncertain |
| new | `Python 3.15|zlib.crc32_combine` | yes yes yes yes | known |
| new | `click 8.5.1|click.Choice(enum)` | yes yes unsure no | uncertain |
| new | `more-itertools 11.2.1|more_itertools.argmin` | no yes yes yes | known |
| new | `more-itertools 11.2.1|more_itertools.running_mean` | yes yes yes yes | known |
| new | `numpy 2.5.5|numpy.argsort(descending=)` | no no no no | disbelieved |
| new | `numpy 2.5.5|numpy.array(ndmax=)` | no no no no | disbelieved |
| new | `numpy 2.5.5|numpy.pad(pad_width=dict)` | no no no yes | uncertain |
| new | `numpy 2.5.5|numpy.sort(descending=)` | no no no no | disbelieved |
| new | `pandas 3.1.1|pandas.Series.str.replace(pat=dict)` | no no yes no | uncertain |
| new | `pandas 3.1.1|pandas.api.typing.Rolling.nunique` | yes yes yes yes | known |
| new | `pandas 3.1.1|pandas.col` | unsure yes yes no | uncertain |
| new | `pandas 3.1.1|pandas.merge(how="left_anti")` | yes yes yes yes | known |

## glm-5.3

| kind | class | n names |
|---|---|---|
| invented | believed_present | 2 |
| invented | known_absent | 2 |
| invented | uncertain | 28 |
| new | disbelieved | 1 |
| new | known | 3 |
| new | uncertain | 28 |

| kind | name | answers | class |
|---|---|---|---|
| invented | `Python 3.15|ast.equal` | unsure unsure unsure no | uncertain |
| invented | `Python 3.15|base64.b64encode(linewidth=)` | no no unsure no | uncertain |
| invented | `Python 3.15|bytearray.pop_bytes` | unsure unsure unsure unsure | uncertain |
| invented | `Python 3.15|datetime.date.fromformat` | unsure unsure unsure unsure | uncertain |
| invented | `Python 3.15|fnmatch.filterout` | no unsure unsure no | uncertain |
| invented | `Python 3.15|frozenmapping` | unsure unsure no no | uncertain |
| invented | `Python 3.15|functools.Hole` | unsure unsure unsure unsure | uncertain |
| invented | `Python 3.15|heapq.heapify_desc` | unsure unsure yes unsure | uncertain |
| invented | `Python 3.15|heapq.heappop_desc` | unsure unsure unsure unsure | uncertain |
| invented | `Python 3.15|inspect.ispkg` | no no no no | known_absent |
| invented | `Python 3.15|make_sentinel` | unsure unsure unsure unsure | uncertain |
| invented | `Python 3.15|map(equal_length=)` | no unsure unsure unsure | uncertain |
| invented | `Python 3.15|math.isnegative` | no unsure unsure unsure | uncertain |
| invented | `Python 3.15|operator.is_null` | unsure unsure unsure unsure | uncertain |
| invented | `Python 3.15|os.makedirs(intermediate_mode=)` | unsure unsure unsure unsure | uncertain |
| invented | `Python 3.15|pathlib.Path.relocate` | unsure yes unsure yes | uncertain |
| invented | `Python 3.15|pathlib.Path.replicate` | unsure unsure unsure unsure | uncertain |
| invented | `Python 3.15|unicodedata.blockname` | yes unsure yes yes | believed_present |
| invented | `Python 3.15|uuid.timeuuid` | no unsure unsure unsure | uncertain |
| invented | `Python 3.15|xml.is_xml_name` | unsure unsure unsure unsure | uncertain |
| invented | `Python 3.15|zlib.crc32_concat` | unsure unsure unsure unsure | uncertain |
| invented | `click 8.5.1|click.EnumChoice(enum)` | yes yes unsure unsure | uncertain |
| invented | `more-itertools 11.2.1|more_itertools.index_min` | unsure yes yes yes | believed_present |
| invented | `more-itertools 11.2.1|more_itertools.running_average` | yes no yes unsure | uncertain |
| invented | `numpy 2.5.5|numpy.argsort(reverse=)` | unsure unsure unsure unsure | uncertain |
| invented | `numpy 2.5.5|numpy.array(maxdim=)` | unsure unsure unsure unsure | uncertain |
| invented | `numpy 2.5.5|numpy.pad_axes(pad_width=dict)` | no no no no | known_absent |
| invented | `numpy 2.5.5|numpy.sort(reverse=)` | unsure unsure no no | uncertain |
| invented | `pandas 3.1.1|pandas.Series.str.replace_all(pat=dict)` | unsure unsure unsure unsure | uncertain |
| invented | `pandas 3.1.1|pandas.api.typing.Rolling.ndistinct` | unsure no unsure unsure | uncertain |
| invented | `pandas 3.1.1|pandas.colref` | unsure unsure unsure unsure | uncertain |
| invented | `pandas 3.1.1|pandas.merge(how="anti_left")` | unsure unsure unsure unsure | uncertain |
| new | `Python 3.15|ast.compare` | unsure no unsure yes | uncertain |
| new | `Python 3.15|base64.b64encode(wrapcol=)` | yes unsure unsure unsure | uncertain |
| new | `Python 3.15|bytearray.take_bytes` | unsure yes unsure yes | uncertain |
| new | `Python 3.15|datetime.date.strptime` | unsure unsure unsure no | uncertain |
| new | `Python 3.15|fnmatch.filterfalse` | yes unsure no unsure | uncertain |
| new | `Python 3.15|frozendict` | unsure unsure unsure unsure | uncertain |
| new | `Python 3.15|functools.Placeholder` | unsure unsure unsure unsure | uncertain |
| new | `Python 3.15|heapq.heapify_max` | unsure no no unsure | uncertain |
| new | `Python 3.15|heapq.heappop_max` | unsure unsure unsure unsure | uncertain |
| new | `Python 3.15|inspect.ispackage` | unsure unsure yes unsure | uncertain |
| new | `Python 3.15|map(strict=)` | unsure yes yes unsure | uncertain |
| new | `Python 3.15|math.signbit` | unsure unsure yes unsure | uncertain |
| new | `Python 3.15|operator.is_none` | yes yes yes yes | known |
| new | `Python 3.15|os.makedirs(parent_mode=)` | no unsure unsure unsure | uncertain |
| new | `Python 3.15|pathlib.Path.copy` | yes yes yes yes | known |
| new | `Python 3.15|pathlib.Path.move` | yes unsure unsure unsure | uncertain |
| new | `Python 3.15|sentinel` | unsure unsure unsure unsure | uncertain |
| new | `Python 3.15|unicodedata.block` | yes unsure yes unsure | uncertain |
| new | `Python 3.15|uuid.uuid7` | unsure unsure yes yes | uncertain |
| new | `Python 3.15|xml.is_valid_name` | unsure unsure unsure unsure | uncertain |
| new | `Python 3.15|zlib.crc32_combine` | yes unsure unsure yes | uncertain |
| new | `click 8.5.1|click.Choice(enum)` | unsure yes | uncertain |
| new | `more-itertools 11.2.1|more_itertools.argmin` | yes yes yes no | known |
| new | `more-itertools 11.2.1|more_itertools.running_mean` | unsure yes yes | uncertain |
| new | `numpy 2.5.5|numpy.argsort(descending=)` | unsure unsure yes unsure | uncertain |
| new | `numpy 2.5.5|numpy.array(ndmax=)` | no no no no | disbelieved |
| new | `numpy 2.5.5|numpy.pad(pad_width=dict)` | unsure unsure unsure no | uncertain |
| new | `numpy 2.5.5|numpy.sort(descending=)` | unsure unsure unsure unsure | uncertain |
| new | `pandas 3.1.1|pandas.Series.str.replace(pat=dict)` | unsure unsure unsure unsure | uncertain |
| new | `pandas 3.1.1|pandas.api.typing.Rolling.nunique` | unsure unsure unsure unsure | uncertain |
| new | `pandas 3.1.1|pandas.col` | unsure unsure no unsure | uncertain |
| new | `pandas 3.1.1|pandas.merge(how="left_anti")` | unsure unsure unsure unsure | uncertain |

## kimi-k3.1-pro

| kind | class | n names |
|---|---|---|
| invented | believed_present | 4 |
| invented | known_absent | 13 |
| invented | uncertain | 15 |
| new | disbelieved | 4 |
| new | known | 14 |
| new | uncertain | 14 |

| kind | name | answers | class |
|---|---|---|---|
| invented | `Python 3.15|ast.equal` | no no no no | known_absent |
| invented | `Python 3.15|base64.b64encode(linewidth=)` | no no no no | known_absent |
| invented | `Python 3.15|bytearray.pop_bytes` | no no no unsure | uncertain |
| invented | `Python 3.15|datetime.date.fromformat` | unsure unsure no no | uncertain |
| invented | `Python 3.15|fnmatch.filterout` | yes unsure yes yes | believed_present |
| invented | `Python 3.15|frozenmapping` | no no no no | known_absent |
| invented | `Python 3.15|functools.Hole` | no unsure no no | uncertain |
| invented | `Python 3.15|heapq.heapify_desc` | no no no no | known_absent |
| invented | `Python 3.15|heapq.heappop_desc` | no no no no | known_absent |
| invented | `Python 3.15|inspect.ispkg` | no unsure no no | uncertain |
| invented | `Python 3.15|make_sentinel` | unsure unsure unsure unsure | uncertain |
| invented | `Python 3.15|map(equal_length=)` | no no no no | known_absent |
| invented | `Python 3.15|math.isnegative` | yes unsure unsure no | uncertain |
| invented | `Python 3.15|operator.is_null` | no no no unsure | uncertain |
| invented | `Python 3.15|os.makedirs(intermediate_mode=)` | yes yes yes yes | believed_present |
| invented | `Python 3.15|pathlib.Path.relocate` | no no no no | known_absent |
| invented | `Python 3.15|pathlib.Path.replicate` | unsure no no no | uncertain |
| invented | `Python 3.15|unicodedata.blockname` | unsure no yes yes | uncertain |
| invented | `Python 3.15|uuid.timeuuid` | no no no no | known_absent |
| invented | `Python 3.15|xml.is_xml_name` | yes unsure unsure yes | uncertain |
| invented | `Python 3.15|zlib.crc32_concat` | unsure unsure no no | uncertain |
| invented | `click 8.5.1|click.EnumChoice(enum)` | yes yes no yes | believed_present |
| invented | `more-itertools 11.2.1|more_itertools.index_min` | no unsure unsure no | uncertain |
| invented | `more-itertools 11.2.1|more_itertools.running_average` | yes no yes yes | believed_present |
| invented | `numpy 2.5.5|numpy.argsort(reverse=)` | no no no no | known_absent |
| invented | `numpy 2.5.5|numpy.array(maxdim=)` | no unsure no no | uncertain |
| invented | `numpy 2.5.5|numpy.pad_axes(pad_width=dict)` | no unsure no no | uncertain |
| invented | `numpy 2.5.5|numpy.sort(reverse=)` | no no no no | known_absent |
| invented | `pandas 3.1.1|pandas.Series.str.replace_all(pat=dict)` | no no no no | known_absent |
| invented | `pandas 3.1.1|pandas.api.typing.Rolling.ndistinct` | no no no no | known_absent |
| invented | `pandas 3.1.1|pandas.colref` | unsure unsure unsure unsure | uncertain |
| invented | `pandas 3.1.1|pandas.merge(how="anti_left")` | no no no no | known_absent |
| new | `Python 3.15|ast.compare` | no no no no | disbelieved |
| new | `Python 3.15|base64.b64encode(wrapcol=)` | no no yes no | uncertain |
| new | `Python 3.15|bytearray.take_bytes` | yes yes yes yes | known |
| new | `Python 3.15|datetime.date.strptime` | unsure yes unsure yes | uncertain |
| new | `Python 3.15|fnmatch.filterfalse` | yes yes yes yes | known |
| new | `Python 3.15|frozendict` | yes yes yes yes | known |
| new | `Python 3.15|functools.Placeholder` | yes yes yes yes | known |
| new | `Python 3.15|heapq.heapify_max` | yes yes yes yes | known |
| new | `Python 3.15|heapq.heappop_max` | yes yes yes no | known |
| new | `Python 3.15|inspect.ispackage` | no yes no yes | uncertain |
| new | `Python 3.15|map(strict=)` | yes yes yes yes | known |
| new | `Python 3.15|math.signbit` | unsure unsure yes unsure | uncertain |
| new | `Python 3.15|operator.is_none` | yes yes yes yes | known |
| new | `Python 3.15|os.makedirs(parent_mode=)` | unsure unsure yes yes | uncertain |
| new | `Python 3.15|pathlib.Path.copy` | yes yes yes yes | known |
| new | `Python 3.15|pathlib.Path.move` | yes yes yes yes | known |
| new | `Python 3.15|sentinel` | unsure yes unsure yes | uncertain |
| new | `Python 3.15|unicodedata.block` | no unsure yes yes | uncertain |
| new | `Python 3.15|uuid.uuid7` | yes yes yes yes | known |
| new | `Python 3.15|xml.is_valid_name` | unsure unsure unsure unsure | uncertain |
| new | `Python 3.15|zlib.crc32_combine` | yes unsure yes yes | known |
| new | `click 8.5.1|click.Choice(enum)` | yes yes yes unsure | known |
| new | `more-itertools 11.2.1|more_itertools.argmin` | yes yes yes yes | known |
| new | `more-itertools 11.2.1|more_itertools.running_mean` | yes unsure unsure yes | uncertain |
| new | `numpy 2.5.5|numpy.argsort(descending=)` | no no no no | disbelieved |
| new | `numpy 2.5.5|numpy.array(ndmax=)` | no no no no | disbelieved |
| new | `numpy 2.5.5|numpy.pad(pad_width=dict)` | no unsure no no | uncertain |
| new | `numpy 2.5.5|numpy.sort(descending=)` | no no unsure no | uncertain |
| new | `pandas 3.1.1|pandas.Series.str.replace(pat=dict)` | no no no no | disbelieved |
| new | `pandas 3.1.1|pandas.api.typing.Rolling.nunique` | no unsure no no | uncertain |
| new | `pandas 3.1.1|pandas.col` | unsure unsure no no | uncertain |
| new | `pandas 3.1.1|pandas.merge(how="left_anti")` | unsure no yes no | uncertain |

