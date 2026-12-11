"""Smoke check of round-6 candidate names (stdlib) in a given Python: prints OK/MISSING per name."""
import importlib, sys
REMOVED = ["unittest.TestCase.assertEquals","unittest.TestCase.assertRegexpMatches","unittest.TestCase.assertAlmostEquals",
 "configparser.SafeConfigParser","configparser.ConfigParser.readfp","locale.format","imp","distutils","ssl.wrap_socket",
 "gzip.GzipFile.filename","cgi","pipes","imghdr","telnetlib","locale.resetlocale","unittest.makeSuite","unittest.findTestCases",
 "ast.Num","ast.Str","pkgutil.get_loader","sqlite3.version","urllib.request.URLopener","glob.glob0","glob.glob1",
 "pathlib.PurePath.is_reserved","platform.java_ver","sre_parse","types.CodeType.co_lnotab","typing.no_type_check_decorator"]
NEW = ["re.prefixmatch","bytearray.take_bytes","math.signbit","math.fmax","math.fmin","math.isnormal","math.issubnormal",
 "math.integer","builtins.frozendict","builtins.sentinel","pathlib.Path.copy","pathlib.Path.move","pathlib.Path.copy_into",
 "heapq.heappop_max","heapq.heappush_max","heapq.heapify_max","functools.Placeholder","operator.is_none","operator.is_not_none",
 "uuid.uuid7","datetime.date.strptime","float.from_number","fnmatch.filterfalse","os.reload_environ","ast.compare",
 "unittest.TestCase.assertStartsWith","unittest.TestCase.assertHasAttr","unittest.TestCase.assertIsSubclass",
 "inspect.ispackage","annotationlib.get_annotations","string.templatelib","compression.zstd","zlib.crc32_combine",
 "xml.is_valid_name","unicodedata.block","threading.synchronized_iterator","asyncio.TaskGroup.cancel","os.path.ALLOW_MISSING"]
def resolve(name):
    parts = name.split("."); obj = None
    for i in range(len(parts), 0, -1):
        try:
            obj = importlib.import_module(".".join(parts[:i])); rest = parts[i:]; break
        except Exception:
            continue
    else:
        try: obj = __builtins__ if isinstance(__builtins__, dict) else vars(__builtins__); obj = obj[parts[0]]; rest = parts[1:]
        except Exception: return False
    if isinstance(obj, dict): return False
    for p in rest:
        if not hasattr(obj, p): return False
        obj = getattr(obj, p)
    return True
print(sys.version.split()[0])
for kind, names in (("removed", REMOVED), ("new", NEW)):
    for n in names:
        ok = resolve(n)
        bad = (ok if kind == "removed" else not ok)
        print(f"{kind:8} {'EXISTS ' if ok else 'MISSING'} {'<-- unexpected' if bad else ''} {n}")
