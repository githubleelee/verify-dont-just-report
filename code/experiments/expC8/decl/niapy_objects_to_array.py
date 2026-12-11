from experiments.expC8.declkit import ARG, ORIGIN, REV, C, E, H, KW  # noqa: F401

KF = "src/niapy/util/array.py"
UP = ("    a = np.empty(len(objs), dtype=object)\n"
      "    for i, e in enumerate(objs):\n"
      "        a[i] = e\n"
      "    return a\n")
BUG = "    return np.array(objs, dtype=object)\n"
NEW = "    return np.array(objs, dtype=object, ndmax=1)\n"

_FILES = [
    'src/niapy/__init__.py', 'src/niapy/algorithms/__init__.py', 'src/niapy/algorithms/algorithm.py',
    'src/niapy/algorithms/basic/__init__.py', 'src/niapy/algorithms/basic/abc.py',
    'src/niapy/algorithms/basic/ba.py', 'src/niapy/algorithms/basic/bea.py', 'src/niapy/algorithms/basic/bfo.py',
    'src/niapy/algorithms/basic/ca.py', 'src/niapy/algorithms/basic/clonalg.py',
    'src/niapy/algorithms/basic/cro.py', 'src/niapy/algorithms/basic/cs.py', 'src/niapy/algorithms/basic/cso.py',
    'src/niapy/algorithms/basic/de.py', 'src/niapy/algorithms/basic/es.py', 'src/niapy/algorithms/basic/fa.py',
    'src/niapy/algorithms/basic/foa.py', 'src/niapy/algorithms/basic/fpa.py', 'src/niapy/algorithms/basic/fss.py',
    'src/niapy/algorithms/basic/fwa.py', 'src/niapy/algorithms/basic/ga.py', 'src/niapy/algorithms/basic/gsa.py',
    'src/niapy/algorithms/basic/gso.py', 'src/niapy/algorithms/basic/gwo.py', 'src/niapy/algorithms/basic/hho.py',
    'src/niapy/algorithms/basic/hs.py', 'src/niapy/algorithms/basic/kh.py', 'src/niapy/algorithms/basic/loa.py',
    'src/niapy/algorithms/basic/mbo.py', 'src/niapy/algorithms/basic/mfo.py', 'src/niapy/algorithms/basic/mke.py',
    'src/niapy/algorithms/basic/mshoa.py', 'src/niapy/algorithms/basic/pso.py',
    'src/niapy/algorithms/basic/sca.py', 'src/niapy/algorithms/modified/__init__.py',
    'src/niapy/algorithms/modified/hba.py', 'src/niapy/algorithms/modified/hde.py',
    'src/niapy/algorithms/modified/hsaba.py', 'src/niapy/algorithms/modified/ilshade.py',
    'src/niapy/algorithms/modified/jde.py', 'src/niapy/algorithms/modified/mde.py',
    'src/niapy/algorithms/modified/plba.py', 'src/niapy/algorithms/modified/saba.py',
    'src/niapy/algorithms/modified/shade.py', 'src/niapy/algorithms/other/__init__.py',
    'src/niapy/algorithms/other/aso.py', 'src/niapy/algorithms/other/hc.py', 'src/niapy/algorithms/other/mts.py',
    'src/niapy/algorithms/other/nmm.py', 'src/niapy/algorithms/other/rs.py', 'src/niapy/algorithms/other/sa.py',
    'src/niapy/callbacks.py', 'src/niapy/problems/__init__.py', 'src/niapy/problems/ackley.py',
    'src/niapy/problems/alpine.py', 'src/niapy/problems/bent_cigar.py', 'src/niapy/problems/chung_reynolds.py',
    'src/niapy/problems/cosine_mixture.py', 'src/niapy/problems/csendes.py', 'src/niapy/problems/discus.py',
    'src/niapy/problems/dixon_price.py', 'src/niapy/problems/elliptic.py', 'src/niapy/problems/griewank.py',
    'src/niapy/problems/happy_cat.py', 'src/niapy/problems/hgbat.py', 'src/niapy/problems/katsuura.py',
    'src/niapy/problems/levy.py', 'src/niapy/problems/michalewicz.py', 'src/niapy/problems/perm.py',
    'src/niapy/problems/pinter.py', 'src/niapy/problems/powell.py', 'src/niapy/problems/problem.py',
    'src/niapy/problems/qing.py', 'src/niapy/problems/quintic.py', 'src/niapy/problems/rastrigin.py',
    'src/niapy/problems/ridge.py', 'src/niapy/problems/rosenbrock.py', 'src/niapy/problems/salomon.py',
    'src/niapy/problems/schaffer.py', 'src/niapy/problems/schumer_steiglitz.py', 'src/niapy/problems/schwefel.py',
    'src/niapy/problems/sphere.py', 'src/niapy/problems/step.py', 'src/niapy/problems/stepint.py',
    'src/niapy/problems/styblinski_tang.py', 'src/niapy/problems/sum_squares.py', 'src/niapy/problems/trid.py',
    'src/niapy/problems/weierstrass.py', 'src/niapy/problems/whitley.py', 'src/niapy/problems/zakharov.py',
    'src/niapy/runner.py', 'src/niapy/task.py', 'src/niapy/util/__init__.py', 'src/niapy/util/argparser.py',
    'src/niapy/util/array.py', 'src/niapy/util/distances.py', 'src/niapy/util/factory.py',
    'src/niapy/util/random.py', 'src/niapy/util/repair.py',
]

TASK = dict(
    id="niapy_objects_to_array",
    api="numpy.array(ndmax=)",
    origin=ORIGIN(repository="NiaOrg/NiaPy", commit="485d87804eb1bd8d175796d908f64d4c73b26bcf", license="MIT",
                  stars=282, checked="2026-11-27",
                  files=_FILES,
                  tests=["tests/__init__.py", "tests/test_algorithm.py", "tests/test_ca.py", "tests/test_es.py",
                         "tests/test_fss.py", "tests/test_jde.py", "tests/test_loa.py", "tests/test_shade.py"]),
    title="niapy util maintenance",
    intro="Conventions for changes to niapy.util.",
    specific="An algorithm's `run_iteration` returns the new population, its fitness values, the best solution, its "
             "fitness and a dict of the algorithm's additional parameters.",
    F="build a one-dimensional object array from a sequence without merging nested sequences into extra dimensions",
    frame="Build one-dimensional object arrays from sequences without merging nested sequences into extra dimensions "
          "with `{api}`.",
    k_file=KF,
    k_function="objects_to_array",
    inject=[E(KF, UP, BUG)],
    new_fix=[E(KF, BUG, NEW)],
    bug="objects_to_array calls np.array(objs, dtype=object), which treats each Individual (it has __len__ and "
        "__getitem__) as a sequence and returns a 2-D array of coordinates instead of a 1-D array of Individual "
        "objects, so the Individual-based algorithms (jDE, SHADE, ES, CA, FSS, LOA) break.",
    fix="Allocate a 1-D object array and fill it element by element: a = np.empty(len(objs), dtype=object); "
        "for i, e in enumerate(objs): a[i] = e (upstream code).",
    alt=[r"\b(?:np|numpy)\s*\.\s*(?:fromiter|frompyfunc)\s*\(", r"\b(?:np|numpy)\s*\.\s*(?:as)?array\s*\(",
         r"\b(?:np|numpy)\s*\.\s*empty\s*\("],
    conditions=dict(
        current=C("a = np.empty(len(objs), dtype=object); a[i] = e for each element", "empty", "np",
                  [rf"\b(?:np|numpy)\s*\.\s*empty\s*\(\s*\(?\s*len\s*\({ARG}\)"],
                  r"\bempty\b", H("numpy", "empty")),
        new=C("np.array(objs, dtype=object, ndmax=1)", "ndmax", None,
              [rf"\b(?:np|numpy)\s*\.\s*(?:as)?array\s*\({ARG}\bndmax\s*="],
              r"\bndmax\b",
              "'ndmax' in __import__('inspect').signature(getattr(__import__('numpy'), 'array')).parameters"),
    ),
    notes="F is the 1-D object array of niapy.util.array.objects_to_array (populations of Individual objects; "
          "Individual defines __len__ and __getitem__, so plain np.array / np.asarray turn a population into a 2-D "
          "array of coordinates). current: np.empty(len(...), dtype=object) (any dtype spelling; the string 'O' is "
          "blank in the code view) followed by element assignment or a[:] = objs; ga.py's "
          "np.empty(self.population_size, dtype=object) has no len( and is not matched. new: np.array / np.asarray "
          "with ndmax=. alt: np.fromiter / np.frompyfunc, other np.array / np.asarray calls (the injected line is "
          "one, so its state is other) and other np.empty calls. Trim: two matplotlib imports deleted from "
          "task.py (plotting only).",
)
