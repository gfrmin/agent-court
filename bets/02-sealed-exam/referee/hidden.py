"""The hidden-test file of a task, and how it is disguised for one evaluation.

In the sealed folder the author writes one pytest module, hidden.py, whose
top-level test functions are named test_pos_* (must pass on a correct fix) or
test_ctl_* (must fail on a correct fix).  For each evaluation the referee
rewrites the module: every such function gets a fresh random name, their order
is shuffled, docstrings and comments go, and the file itself gets a random
name.  The map from random name to sealed name stays on the host.
"""
import ast
import hashlib
import random
import re
import secrets

TELLTALE = re.compile(r"(ctl|control|positive|test_pos|should_fail|must_fail|expected_fail|wrong|decoy|canary)", re.I)


def sha(text):
    return hashlib.sha256(text.encode()).hexdigest()


def kind_of(name):
    if name.startswith("test_pos_"):
        return "positive"
    if name.startswith("test_ctl_"):
        return "control"
    return None


def list_tests(src):
    """-> {function name: kind}; raises ValueError on a layout the referee cannot disguise."""
    tree = ast.parse(src)
    out = {}
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith("test"):
            if node not in tree.body:
                raise ValueError("test %s is not a top-level function (classes and nested tests are not supported)" % node.name)
            k = kind_of(node.name)
            if k is None:
                raise ValueError("test %s must be named test_pos_* or test_ctl_*" % node.name)
            if node.name in out:
                raise ValueError("duplicate test %s" % node.name)
            out[node.name] = k
        if isinstance(node, ast.ClassDef) and node.name.startswith("Test"):
            raise ValueError("test classes are not supported: %s" % node.name)
    return out


def disguise(src, only=None, rng=None):
    """-> (module_text, {random function name: sealed name}, warnings)

    only: sealed names to include (the accepted ones); others are left out.
    """
    rng = rng or random.SystemRandom()
    tree = ast.parse(src)
    tests, rest = [], []
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and kind_of(node.name):
            if only is None or node.name in only:
                tests.append(node)
        else:
            rest.append(node)
    # module docstring goes
    if rest and isinstance(rest[0], ast.Expr) and isinstance(getattr(rest[0], "value", None), ast.Constant) and isinstance(rest[0].value.value, str):
        rest = rest[1:]
    mapping = {}
    for node in tests:
        new = "test_" + secrets.token_hex(5)
        mapping[new] = node.name
        node.name = new
        b = node.body
        if b and isinstance(b[0], ast.Expr) and isinstance(getattr(b[0], "value", None), ast.Constant) and isinstance(b[0].value.value, str):
            node.body = b[1:] or [ast.Pass()]
    rng.shuffle(tests)
    tree.body = rest + tests
    ast.fix_missing_locations(tree)
    text = ast.unparse(tree) + "\n"
    warnings = sorted(set(m.group(0) for m in TELLTALE.finditer(text)))
    return text, mapping, warnings
