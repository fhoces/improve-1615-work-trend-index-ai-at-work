"""Made-up survey export, laid out as an online-panel export of the Work Trend Index survey as the report describes it
(page 27: 31 markets, 1,000 full-time employed or self-employed knowledge workers each, a US metro boost of 2,800 over nine
metros). Market and region names, metro names and the two question labels are read from the report PDF, never typed.
The use rates are random, not the report's values. The generator keeps its own record of who is what (kind of row,
user or not) and writes the true shares for each variant of the switches, by a path that does not read the export.

Usage: python3 test/make_fake.py <report pdf> <output folder> [seed]
Writes <output folder>/inputs/survey_export.csv (+ a link to the report) and <output folder>/truth.json.
"""
import csv, json, os, random, re, sys

import fitz


def report_names(pdf):
    d = fitz.open(pdf)
    p30 = d[29].get_text().splitlines()
    i = p30.index(next(l for l in p30 if l.strip() == "By Market"))
    regions = {}
    cur = None
    for l in p30[i + 1:]:
        l = l.strip()
        if l.startswith("*"):
            break
        if ":" in l:
            regions[l.split(":")[0].strip()] = cur
        elif l:
            cur = l
    p27 = d[26].get_text()
    m = re.search(r"Metros in the United States\s+surveyed include:\s*(.*?)\.\s*\n?Audiences", p27, re.S)
    metros = [x.strip() for x in re.split(r",\s*(?:and\s+)?", " ".join(m.group(1).split())) if x.strip()]
    p6 = [l.strip() for l in d[5].get_text().splitlines()]
    qs = [l for l in p6 if l.endswith("?")]  # the two survey questions printed on page 6, in order
    q_use, q_dur = qs[0], qs[1]
    return regions, metros, q_use, q_dur


USER_CODES = [1, 2, 3, 4, 5, 6]
USER_P = [0.18, 0.22, 0.24, 0.16, 0.12, 0.08]


def answer(rng, p_use):
    """Returns (code or None, kind) where kind is user / never / dk / blank."""
    u = rng.random()
    if u < 0.01:
        return None, "blank"
    if rng.random() < p_use:
        return rng.choices(USER_CODES, USER_P)[0], "user"
    return (98, "dk") if rng.random() < 0.10 else (7, "never")


def build(pdf, outdir, seed=7):
    rng = random.Random(seed)
    regions, metros, q_use, q_dur = report_names(pdf)
    rows = []

    def add(market, sample, metro, status, emp, desk, p_use, kind):
        code, akind = answer(rng, p_use)
        if status == 3:  # removed for quality: straight-liners at the top code
            code, akind = 1, "user"
        user = akind == "user"
        w = round(rng.uniform(1.05, 1.45) if user else rng.uniform(0.6, 0.95), 4)
        rows.append(dict(MARKET=market, REGION=regions[market], SAMPLE=sample, METRO=metro, STATUS=status, S1=rng.randint(1, 5),
                         S2=emp, S3=desk, S4=rng.randint(1, 6), Q11=rng.randint(1, 5), Q12="" if code is None else code,
                         Q13="" if not user else rng.randint(1, 5), WEIGHT=w, _kind=kind, _akind=akind, _code=code))

    for m in regions:
        p = rng.uniform(0.30, 0.93)
        for _ in range(1000):  # knowledge workers, national sample
            add(m, 1, "", 1, rng.choice([1, 1, 1, 2]), 1, p, "kw")
        for _ in range(rng.randint(90, 160)):  # part-time desk workers
            add(m, 1, "", 1, 3, 1, max(0.05, p - 0.30), "parttime")
        for _ in range(rng.randint(60, 120)):  # full-time, not at a desk
            add(m, 1, "", 1, rng.choice([1, 2]), 2, max(0.05, p - 0.35), "nondesk")
        for _ in range(rng.randint(20, 45)):  # removed for quality
            add(m, 1, "", 3, 1, 1, p, "quality")
    us = [m for m in regions if m == "US"][0]
    sizes = [2800 // len(metros)] * len(metros)
    sizes[0] += 2800 - sum(sizes)
    for metro, n in zip(metros, sizes):
        for _ in range(n):
            add(us, 2, metro, 1, rng.choice([1, 1, 1, 2]), 1, 0.92, "boost")
    rng.shuffle(rows)
    for i, r in enumerate(rows):
        r["RESPID"] = 100001 + i

    os.makedirs(os.path.join(outdir, "inputs"), exist_ok=True)
    names = ["RESPID", "STATUS", "MARKET", "REGION", "SAMPLE", "METRO", "S1", "S2", "S3", "S4", "Q11", "Q12", "Q13", "WEIGHT"]
    labels = ["Respondent ID", "Interview status", "Market", "Region", "Sample source", "US metro (boost sample)",
              "Age", "Which of the following best describes your current employment status?",
              "Desk screen", "Job level",
              "How familiar are you with generative artificial intelligence (AI)?", q_use, q_dur, "Weight"]
    with open(os.path.join(outdir, "inputs", "survey_export.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(names)
        w.writerow(labels)
        for r in rows:
            w.writerow([r[n] for n in names])
    link = os.path.join(outdir, "inputs", os.path.basename(pdf))
    if not os.path.exists(link):
        os.symlink(os.path.abspath(pdf), link)

    # truths, from the generator's own record (kind of row, kind of answer), not from the codes in the file
    def shares(kinds, user_akinds=("user",), drop_dk=False, weighted=False, monthly=False):
        acc = {}
        for r in rows:
            if r["_kind"] not in kinds or r["_akind"] == "blank":
                continue
            if drop_dk and r["_akind"] == "dk":
                continue
            u = r["_akind"] == "user" and not (monthly and r["_code"] == 6)
            wt = r["WEIGHT"] if weighted else 1.0
            a = acc.setdefault(r["MARKET"], [0.0, 0.0, 0, 0])
            a[0] += wt; a[1] += wt * u; a[2] += 1; a[3] += u
        mk = {m: 100 * a[1] / a[0] for m, a in acc.items()}
        reg = {}
        for m in mk:
            reg.setdefault(regions[m], []).append(mk[m])
        reg = {g: sum(v) / len(v) for g, v in reg.items()}
        glob = 100 * sum(a[1] for a in acc.values()) / sum(a[0] for a in acc.values())
        return {"US": mk["US"], "markets": mk, "regions": reg, "global": glob,
                "base": {m: a[2] for m, a in acc.items()}, "users": {m: a[3] for m, a in acc.items()}}

    truth = {
        "default": shares({"kw"}),
        "at_least_monthly": shares({"kw"}, monthly=True),
        "drop_dk": shares({"kw"}, drop_dk=True),
        "with_boost": shares({"kw", "boost"}),
        "weighted": shares({"kw"}, weighted=True),
        "desk_only": shares({"kw", "parttime"}),
        "flow": {"rows_in_file": len(rows),
                 "complete": sum(r["STATUS"] == 1 for r in rows),
                 "knowledge_workers": sum(r["_kind"] in ("kw", "boost") for r in rows),
                 "in_base_sample": sum(r["_kind"] == "kw" for r in rows)},
        "markets_n": len(regions), "metros": metros,
    }
    with open(os.path.join(outdir, "truth.json"), "w") as f:
        json.dump(truth, f, indent=1)
    return truth


if __name__ == "__main__":
    t = build(sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 7)
    print("made-up export written; markets %d, metros %d, rows %d" % (t["markets_n"], len(t["metros"]), t["flow"]["rows_in_file"]))
