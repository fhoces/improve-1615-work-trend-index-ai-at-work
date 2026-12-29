"""From the respondent file of the 2024 Work Trend Index survey to the share of knowledge workers who use
generative AI at work, by market, by region and over all markets (report, printed page 30).

Usage: python3 code/run_all.py <inputs folder> [<output folder>] [--settings <file>]
The inputs folder holds the report PDF and the survey export named in settings.json.
Every open choice is a switch in settings.json; see out/choices.tsv for its place in the report.
Our code, never run on the authors' data: the respondent file is not public.
"""
import csv
import json
import os
import re
import sys


def stop(msg):
    sys.exit("STOP: " + msg)


def norm(s):
    return re.sub(r"\s+", " ", s.replace("\u2019", "'")).strip().lower()


def question_text(pdf_path, page, number):
    """Read the use question from the report itself: the n-th line of the page that ends with a question mark.
    No wording of the authors is typed here or in settings.json."""
    try:
        import fitz
    except ImportError:
        stop("PyMuPDF (fitz) is needed to read the question from the report")
    if not os.path.exists(pdf_path):
        stop("report PDF not found: " + pdf_path)
    qs = [l.strip() for l in fitz.open(pdf_path)[page - 1].get_text().splitlines() if l.strip().endswith("?")]
    if not 1 <= number <= len(qs):
        stop("question %d not found on page %d of the report" % (number, page))
    return qs[number - 1]


def read_export(path):
    if not os.path.exists(path):
        stop("survey export not found: " + path)
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.reader(f))
    if len(rows) < 3:
        stop("survey export has no data rows")
    names, labels, data = rows[0], rows[1], rows[2:]
    return names, labels, [dict(zip(names, r)) for r in data]


def to_int(v):
    v = v.strip()
    return int(float(v)) if v else None


def compute(inputs, settings):
    S = settings
    C = S["columns"]
    names, labels, recs = read_export(os.path.join(inputs, S["export_csv"]))
    for k in ("id", "status", "market", "region", "sample", "employment", "desk"):
        if C[k] not in names:
            stop("column %s (%s) missing from the export" % (C[k], k))

    # C7: the use question's column
    if S["C7_use_column_by"] == "label":
        q = question_text(os.path.join(inputs, S["report_pdf"]), S["question_page"], S["question_number"])
        hits = [n for n, l in zip(names, labels) if norm(l) == norm(q)]
        if len(hits) != 1:
            stop("the use question's label matches %d columns of the export (need exactly 1)" % len(hits))
        qcol = hits[0]
    else:
        qcol = S["C7_use_column_name"]
        if qcol not in names:
            stop("use column %s missing" % qcol)

    log = {"rows_in_file": len(recs)}
    # a. completed interviews
    recs = [r for r in recs if to_int(r[C["status"]]) in S["status_complete"]]
    log["complete"] = len(recs)
    # b. knowledge workers (C4)
    emp_ok = set(S["C4_employment_codes_kept"])
    desk_ok = set(S["C4_desk_codes_kept"])
    if S["C4_screen"] == "employment_and_desk":
        recs = [r for r in recs if to_int(r[C["employment"]]) in emp_ok and to_int(r[C["desk"]]) in desk_ok]
    elif S["C4_screen"] == "desk_only":
        recs = [r for r in recs if to_int(r[C["desk"]]) in desk_ok]
    else:
        stop("unknown C4_screen")
    log["knowledge_workers"] = len(recs)
    # c. the national samples (C3); the US metro boost only if switched in
    nat = S["C3_sample_national_code"]
    if S["C3_us_base"] == "national_only":
        recs = [r for r in recs if to_int(r[C["sample"]]) == nat]
    elif S["C3_us_base"] != "national_plus_boost":
        stop("unknown C3_us_base")
    log["in_base_sample"] = len(recs)
    # d, e. users and denominator (C1, C2)
    use = set(S["C1_use_codes"])
    dk = S["C2_dont_know_code"]
    valid = set(int(k) for k in S["C1_scale"])
    kept = []
    for r in recs:
        a = to_int(r[qcol])
        if a is None:
            continue
        if a not in valid:
            stop("answer code %s of respondent %s is not on the scale in settings" % (a, r[C["id"]]))
        if a == dk and S["C2_dont_know"] == "drop":
            continue
        r["_user"] = 1 if a in use else 0
        if S["C5_weights"] == "none":
            r["_w"] = 1.0
        elif S["C5_weights"] == "column":
            if C["weight"] not in names:
                stop("weights switched on but no weight column")
            r["_w"] = float(r[C["weight"]])
        else:
            stop("unknown C5_weights")
        kept.append(r)
    log["answered"] = len(kept)

    # g. shares
    by_m = {}
    for r in kept:
        m = by_m.setdefault(r[C["market"]], {"region": r[C["region"]], "n": 0, "users": 0, "wn": 0.0, "wu": 0.0})
        m["n"] += 1
        m["users"] += r["_user"]
        m["wn"] += r["_w"]
        m["wu"] += r["_w"] * r["_user"]
    markets = {k: dict(v, share=100 * v["wu"] / v["wn"]) for k, v in by_m.items()}
    regions = {}
    for k, v in markets.items():
        regions.setdefault(v["region"], []).append(k)
    reg_share = {}
    for g, ms in regions.items():
        if S["C6_region"] == "equal_mean_of_markets":
            reg_share[g] = sum(markets[m]["share"] for m in ms) / len(ms)
        elif S["C6_region"] == "pooled":
            reg_share[g] = 100 * sum(markets[m]["wu"] for m in ms) / sum(markets[m]["wn"] for m in ms)
        else:
            stop("unknown C6_region")
    if S["C6_global"] == "pooled_responses":
        glob = 100 * sum(v["wu"] for v in markets.values()) / sum(v["wn"] for v in markets.values())
    elif S["C6_global"] == "equal_mean_of_markets":
        glob = sum(v["share"] for v in markets.values()) / len(markets)
    else:
        stop("unknown C6_global")
    if S["main_market"] not in markets:
        stop("main market %s has no respondents" % S["main_market"])
    return {"use_column": qcol, "flow": log, "markets": markets, "regions": reg_share, "global": glob,
            "main": markets[S["main_market"]]["share"]}


def main():
    args = sys.argv[1:]
    here = os.path.dirname(os.path.abspath(__file__))
    sfile = os.path.join(here, "settings.json")
    if "--settings" in args:
        i = args.index("--settings")
        sfile = args[i + 1]
        del args[i:i + 2]
    if not args:
        stop("usage: python3 code/run_all.py <inputs folder> [<output folder>] [--settings <file>]")
    inputs = args[0]
    out = args[1] if len(args) > 1 else os.path.join(here, "..", "out", "run")
    with open(sfile) as f:
        settings = json.load(f)
    res = compute(inputs, settings)
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "shares_by_market.tsv"), "w") as f:
        f.write("market\tregion\tbase\tusers\tshare_pct\n")
        for k in sorted(res["markets"]):
            v = res["markets"][k]
            f.write("%s\t%s\t%d\t%d\t%.4f\n" % (k, v["region"], v["n"], v["users"], v["share"]))
    with open(os.path.join(out, "shares_by_region.tsv"), "w") as f:
        f.write("region\tshare_pct\n")
        for k in sorted(res["regions"]):
            f.write("%s\t%.4f\n" % (k, res["regions"][k]))
    with open(os.path.join(out, "summary.txt"), "w") as f:
        f.write("use question column: %s\n" % res["use_column"])
        for k, v in res["flow"].items():
            f.write("%s: %d\n" % (k, v))
        f.write("global share (pct): %.4f\n" % res["global"])
        f.write("main market %s share (pct): %.4f\n" % (settings["main_market"], res["main"]))
    print(open(os.path.join(out, "summary.txt")).read(), end="")


if __name__ == "__main__":
    main()
