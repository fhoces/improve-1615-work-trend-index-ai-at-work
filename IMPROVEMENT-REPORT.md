# Improvement report: code from the report for the share of knowledge workers who use generative AI at work

| | |
|---|---|
| Study | 2024 Work Trend Index Annual Report: AI at Work Is Here. Now Comes the Hard Part |
| Authors | Microsoft and LinkedIn, 2024 |
| Version used | Full report, edition of 7 June 2024 (39 pages), linked from https://www.microsoft.com/en-us/worklab/work-trend-index/ai-at-work-is-here-now-comes-the-hard-part |
| Census score before | 3 of 7: method described in detail; no code or data published |
| Census score after | 4 of 7: code of ours, written from the report, runs from the survey answers to the published shares; mark "our code, never run on the authors' data" |
| Date | 28 December 2026 |
| Done by | Claude Opus 5.5, under the census project's improvement protocol |
| Cost | 3.46 dollars at API list prices: 1.77 for the searches, the code and its checks and 1.69 for the second check and this repository |

## 1. Summary
The report gives the share of knowledge workers who use generative AI at work (71 percent in the US, 75 percent over 31 markets), from a survey run for Microsoft and LinkedIn, but publishes neither the answers nor any code. This improvement adds Python code, written from the report's methodology, that takes a respondent file of such a survey to the shares by market, by region and over all markets, with every choice the report leaves open as a named switch. The code is tested on made-up answers with planted errors; it has never run on the real answers, so the published shares are not computed.

## 2. What the authors published
The report (three editions: 8 May, 9 May and 7 June 2024; the US value is the same in all three), a one-page executive summary, nine one-page summaries for US metro areas, a page for small and medium-sized businesses, and a press kit of chart images. The appendix "Key Global Trends" (printed page 30) prints the shares by market and region. No respondent file, questionnaire, answer options, weights or code.
Searched on 28 December 2026: GitHub repositories ("work trend index", "worktrendindex"): no repository of the authors; DataCite (covers Harvard Dataverse, openICPSR, Zenodo, Dryad, Mendeley Data and figshare), by title, authors and DOI: nothing; two web searches for a posted data file, topline or table by country from Microsoft or the survey firm (Edelman Data & Intelligence): nothing. Searched at scoring on 22 December 2026: the report's page and its links, the publisher's graphics page, Zenodo, Hugging Face: nothing.

## 3. What was improved
`improved/code/run_all.py` takes the survey export to the share of knowledge workers who use generative AI at work: it keeps completed interviews, keeps knowledge workers as page 27 defines them (full-time employed or self-employed, typically at a desk), keeps the national samples (the US metro boost of 2,800 is a switch), counts as a user any answer above "never" to the use question printed on page 6, and computes the share by market, the regional shares and the pooled share over all responses (page 27: global results "aggregated across all responses").
The column of the use question is found by its label, matched against the question text that the code reads from the report PDF at run time (the first question printed on page 6); no wording of the authors is typed into the code or the settings.
`improved/code/settings.json` holds every open choice. `improved/test/` holds a generator of made-up exports, the tests and the planted errors.

## 4. How it was checked
- The generator writes a made-up export of the size and layout the report describes (31 markets of 1,000 knowledge workers each, the US boost of 2,800 over the nine metros named on page 27, part-time and non-desk interviews, interviews removed for quality, blanks, "don't know"), and records the true shares by its own path, without reading the export.
- 53 checks: the US share, the global share, the four regions and all 31 markets under six settings of the switches, the counts at each step, and three stops (a missing column, a question not found in the report, two columns with the same label). All pass.
- 11 planted errors, each in a copy of the code (part-time or non-desk workers kept, interviews removed for quality kept, the metro boost in the US base, "never" counted as use, one frequency left out of use, "don't know" dropped, global as a mean of regions, regions pooled, a weight applied, the market taken from the wrong column): all 11 make the tests fail.
- A run from a clean copy in a new folder gives byte-identical files.
- A second check by a new agent wrote its own version of the steps from the report and the note of choices written before the build, before reading the code, and got the same shares on the made-up export (US 38.3065, global 54.7475 percent, all four regions); three more planted errors (global as an equal mean of markets, blank answers kept as non-users, no status filter) were caught.

## 5. What it does not do
It does not compute 71 percent or 75 percent: the answers are not public. It does not show that the authors' file has this layout, these codes or these answer options. It does not cover the other numbers of the report (the LinkedIn series, the Microsoft 365 signals, the share of users who started less than six months ago, the leader questions).

## 6. Choices the paper does not state
- Answer options and the rule for use: a seven-point frequency scale plus "don't know", use = any frequency above "never" (switches: at least monthly, at least weekly).
- "Don't know": kept in the denominator as a non-user (switch: dropped).
- US base: the national 1,000 only (switch: national plus the metro boost).
- Knowledge worker screen: employment status and the desk question (switch: desk question only).
- Weights: none, as no weight is stated (switch: a weight column).
- Aggregation: region = equal mean of its markets; global = pooled over responses (switches for both).
- Layout of the export: one CSV with variable names and question labels; every column name is a setting.
Details: `improved/out/choices.tsv`.

## 7. How to get the data
The respondent file of the Work Trend Index survey of February and March 2024 is held by Microsoft and its survey firm, Edelman Data & Intelligence. No route to access is published. The report PDF is public on Microsoft's site. The repository holds no data.

## 8. How to run it
Python 3.11 with PyMuPDF 1.27 (to read the question from the report); the standard library otherwise. From the folder `improved/`, with the report PDF in `inputs/` (and, for a holder of the answers, `survey_export.csv` there too, with its column names and codes set in `code/settings.json`):
- `python3 code/run_all.py inputs [<output folder>]`.
- The tests: `python3 test/test_all.py inputs/<report pdf>` (53 checks) and `python3 test/plant_errors.py inputs/<report pdf>` (11 errors planted in copies of the code; a few minutes).
- A made-up export: `python3 test/make_fake.py inputs/<report pdf> <folder> 7` (seed 7 gives the run in `out/made-up-run/`).

## 9. Files
- `README.md` (this repository) and `improved/README.md`.
- `improved/code/`: `run_all.py` and `settings.json` (every open choice).
- `improved/test/`: `make_fake.py` (made-up exports), `test_all.py` (checks), `plant_errors.py` (planted errors).
- `improved/out/`: `checks.txt`, `planted.txt`, `choices.tsv`, and `made-up-run/` (the true shares of the generator and our outputs on the export of seed 7; the export itself is not kept, as it carries the report's questions as labels).
- `improved/inputs/SOURCES.tsv`: the report (public) and the respondent file (not public).
