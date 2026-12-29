"""Plants one error at a time in a copy of code/run_all.py and runs test/test_all.py on the copy. Each must fail.
Usage: python3 test/plant_errors.py <report pdf> [--write <file>]"""
import os, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
CODE = os.path.join(HERE, "..", "code")
pdf = sys.argv[1]
write = sys.argv[sys.argv.index("--write") + 1] if "--write" in sys.argv else None

PLANTS = [
    ("wrong filter: part-time workers kept", 'to_int(r[C["employment"]]) in emp_ok and to_int(r[C["desk"]]) in desk_ok]',
     'to_int(r[C["desk"]]) in desk_ok]'),
    ("wrong filter: workers not at a desk kept", 'to_int(r[C["employment"]]) in emp_ok and to_int(r[C["desk"]]) in desk_ok]',
     'to_int(r[C["employment"]]) in emp_ok]'),
    ("wrong filter: interviews removed for quality kept", 'if to_int(r[C["status"]]) in S["status_complete"]]',
     'if to_int(r[C["status"]]) in S["status_complete"] + [3]]'),
    ("US base takes in the metro boost", 'to_int(r[C["sample"]]) == nat]', 'to_int(r[C["sample"]]) >= nat]'),
    ("never counted as use", 'r["_user"] = 1 if a in use else 0', 'r["_user"] = 1 if a in use or a == 7 else 0'),
    ("a few times a month left out of use", 'use = set(S["C1_use_codes"])', 'use = set(S["C1_use_codes"]) - {5}'),
    ("don't know dropped from the denominator", 'if a == dk and S["C2_dont_know"] == "drop":', 'if a == dk:'),
    ("wrong aggregation: global as mean of regions",
     'glob = 100 * sum(v["wu"] for v in markets.values()) / sum(v["wn"] for v in markets.values())',
     'glob = sum(reg_share.values()) / len(reg_share)'),
    ("wrong aggregation: regions pooled", 'reg_share[g] = sum(markets[m]["share"] for m in ms) / len(ms)',
     'reg_share[g] = 100 * sum(markets[m]["wu"] for m in ms) / sum(markets[m]["wn"] for m in ms)'),
    ("a weight applied when weights are off", 'r["_w"] = 1.0', 'r["_w"] = float(r[C["weight"]])'),
    ("wrong key: market taken from the region column", 'by_m.setdefault(r[C["market"]],', 'by_m.setdefault(r[C["region"]],'),
]
out, allfail = [], True
for name, old, new in PLANTS:
    d = tempfile.mkdtemp()
    shutil.copy(os.path.join(CODE, "settings.json"), d)
    src = open(os.path.join(CODE, "run_all.py")).read()
    if src.count(old) != 1:
        sys.exit("plant '%s' does not apply (text found %d times)" % (name, src.count(old)))
    open(os.path.join(d, "run_all.py"), "w").write(src.replace(old, new))
    p = subprocess.run([sys.executable, os.path.join(HERE, "test_all.py"), pdf, "--code", d], capture_output=True, text=True)
    caught = p.returncode != 0
    allfail &= caught
    out.append("%s\t%s\t%s" % ("CAUGHT" if caught else "MISSED", name, p.stdout.splitlines()[0] if p.stdout else p.stderr[-200:]))
text = "\n".join(out) + "\n%s: %d planted errors, %d caught\n" % ("ALL CAUGHT" if allfail else "SOME MISSED", len(PLANTS),
                                                                    sum(l.startswith("CAUGHT") for l in out))
if write:
    open(write, "w").write(text)
print(text)
sys.exit(0 if allfail else 1)
