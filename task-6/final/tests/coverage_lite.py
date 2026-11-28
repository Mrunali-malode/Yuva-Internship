"""Dependency-free line coverage for the app/ package (stdlib only).
Run: python tests/coverage_lite.py   -> prints table, writes docs/coverage_capstone.txt
(Equivalent in spirit to `coverage run`; use the real tool if you have it.)"""
import os, sys, threading, types, unittest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APP = os.path.join(ROOT, "app") + os.sep
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, "tests"))
hit = {}


def tracer(frame, event, arg):
    fn = frame.f_code.co_filename
    if not fn.startswith(APP):
        return None
    def local(frame, event, arg):
        if event == "line":
            hit.setdefault(fn, set()).add(frame.f_lineno)
        return local
    hit.setdefault(fn, set()).add(frame.f_lineno)
    return local


def executable_lines(path):
    code = compile(open(path, encoding="utf-8").read(), path, "exec")
    lines, stack = set(), [code]
    while stack:
        c = stack.pop()
        lines |= {l for _, _, l in c.co_lines() if l}
        stack += [k for k in c.co_consts if isinstance(k, types.CodeType)]
    lines.discard(1) if False else None
    return lines


def main():
    sys.settrace(tracer); threading.settrace(tracer)
    suite = unittest.defaultTestLoader.discover(os.path.join(ROOT, "tests"))
    res = unittest.TextTestRunner(stream=open(os.devnull, "w")).run(suite)
    sys.settrace(None); threading.settrace(None)
    rows, T, M = [], 0, 0
    for f in sorted(os.listdir(APP)):
        if not f.endswith(".py"): continue
        p = os.path.join(APP, f); ex = executable_lines(p); miss = sorted(ex - hit.get(p, set()))
        T += len(ex); M += len(miss)
        rows.append((f"app/{f}", len(ex), len(miss), f"{100 * (len(ex) - len(miss)) // max(len(ex), 1)}%", ",".join(map(str, miss))))
    out = [f"{'Name':22}{'Stmts':>6}{'Miss':>6}{'Cover':>7}  Missing", "-" * 60]
    out += [f"{n:22}{s:>6}{m:>6}{c:>7}  {x}" for n, s, m, c, x in rows]
    out += ["-" * 60, f"{'TOTAL':22}{T:>6}{M:>6}{100 * (T - M) // T:>6}%", f"tests: {res.testsRun}, failures: {len(res.failures) + len(res.errors)}"]
    text = "\n".join(out); print(text)
    open(os.path.join(ROOT, "docs", "coverage_capstone.txt"), "w").write(text + "\n")


if __name__ == "__main__":
    main()
