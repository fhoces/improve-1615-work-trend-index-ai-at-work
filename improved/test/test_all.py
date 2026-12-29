"""Tests of code/run_all.py on made-up answers whose true shares the generator records by its own path.
Usage: python3 test/test_all.py <report pdf> [--code <code folder>] [--write <checks file>]
Exit 0 when every check passes, 1 otherwise. No printed value of the report is used here."""
import copy, csv, importlib.util, json, os, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import make_fake

args = sys.argv[1:]
pdf = args[0]
code = os.path.join(HERE, "..", "code")
write = None
if "--code" in args:
    code = args[args.index("--code") + 1]
if "--write" in args:
    write = args[args.index("--write") + 1]

spec = importlib.util.spec_from_file_location("run_all", os.path.join(code, "run_all.py"))
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
base = json.load(open(os.path.join(code, "settings.json")))

tmp = tempfile.mkdtemp()
truth = make_fake.build(pdf, tmp, seed=11)
inputs = os.path.join(tmp, "inputs")
lines, ok = [], True


def check(name, ours, true, tol=1e-9):
    global ok
    good = abs(ours - true) <= tol
    ok &= good
    lines.append("%s\t%s\tours %.6f\ttrue %.6f" % ("PASS" if good else "FAIL", name, ours, true))


def run(settings):
    try:
        return mod.compute(inputs, settings)
    except SystemExit as e:
        return {"stopped": str(e)}


variants = {
    "default": {},
    "at_least_monthly": {"C1_use_codes": base["C1_alternatives"]["at_least_monthly"]},
    "drop_dk": {"C2_dont_know": "drop"},
    "with_boost": {"C3_us_base": "national_plus_boost"},
    "weighted": {"C5_weights": "column"},
    "desk_only": {"C4_screen": "desk_only"},
}
for v, change in variants.items():
    s = copy.deepcopy(base)
    s.update(change)
    r = run(s)
    if "stopped" in r:
        ok = False
        lines.append("FAIL\t%s\tstopped: %s" % (v, r["stopped"]))
        continue
    t = truth[v]
    check(v + ": US share (main number)", r["main"], t["US"])
    check(v + ": global share", r["global"], t["global"])
    for g in sorted(t["regions"]):
        check(v + ": region " + g, r["regions"].get(g, -1), t["regions"][g])
    bad = [m for m in t["markets"] if abs(r["markets"].get(m, {"share": -1})["share"] - t["markets"][m]) > 1e-9]
    check(v + ": markets off (count)", len(bad), 0)
    if v == "default":
        nb = [m for m in t["base"] if r["markets"][m]["n"] != t["base"][m] or r["markets"][m]["users"] != t["users"][m]]
        check("default: markets with a wrong base or user count", len(nb), 0)
        for k, n in truth["flow"].items():
            check("default: flow " + k, r["flow"][k], n)
        check("default: number of markets", len(r["markets"]), truth["markets_n"])

# the code must stop with a message on a missing column and on a label that is not found
s = copy.deepcopy(base)
s["columns"] = dict(s["columns"], desk="S3X")
r = run(s)
check("stop when a needed column is missing (1 = stopped)", int("stopped" in r), 1)
s = copy.deepcopy(base)
s["question_number"] = 9
r = run(s)
check("stop when the use question is not in the report (1 = stopped)", int("stopped" in r), 1)
# the label must match exactly one column: a second column with the same label must stop the run
with open(os.path.join(inputs, "survey_export.csv"), newline="") as f:
    rows = list(csv.reader(f))
i = rows[0].index("Q11")
rows[1][i] = rows[1][rows[0].index("Q12")]
alt = os.path.join(tmp, "alt")
os.makedirs(alt)
with open(os.path.join(alt, "survey_export.csv"), "w", newline="") as f:
    csv.writer(f).writerows(rows)
os.symlink(os.path.abspath(pdf), os.path.join(alt, os.path.basename(pdf)))
try:
    mod.compute(alt, base)
    stopped = 0
except SystemExit:
    stopped = 1
check("stop when two columns carry the use question's label (1 = stopped)", stopped, 1)

# the command line runs end to end and writes its files
p = subprocess.run([sys.executable, os.path.join(code, "run_all.py"), inputs, os.path.join(tmp, "out")], capture_output=True, text=True)
check("command line exit code", p.returncode, 0)
check("command line wrote shares_by_market.tsv (1 = yes)", int(os.path.exists(os.path.join(tmp, "out", "shares_by_market.tsv"))), 1)

text = "\n".join(lines) + "\n%s: %d checks, %d failed\n" % ("ALL PASS" if ok else "FAILED", len(lines), sum(l.startswith("FAIL") for l in lines))
if write:
    open(write, "w").write(text)
print(text.splitlines()[-1])
if not ok:
    print("\n".join(l for l in lines if l.startswith("FAIL"))[:3000])
sys.exit(0 if ok else 1)
