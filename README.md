# Improvement of "2024 Work Trend Index Annual Report: AI at Work Is Here. Now Comes the Hard Part" (Microsoft and LinkedIn)

Report of 8 May 2024. The version used is the edition of 7 June 2024 (39 pages).

**What was improved, and how it was checked: see the report, [IMPROVEMENT-REPORT.md](IMPROVEMENT-REPORT.md).**

This repository holds one improvement made by the census of quantitative analyses of AI and the US economy: Python code, written from the report
by the census project, that goes from the answers of the survey to the share of knowledge workers who use generative AI at work, by market, by
region and over all markets (printed page 30 of the report). **It holds code and no result.** The answers are not public, so the code has been run
only on made-up files, and no result was compared with the report. **It has never run on the authors' data.**
Everything is in `improved/`. It holds none of the authors' materials and no data.

## Where to get the original materials

- **The report**: https://www.microsoft.com/en-us/worklab/work-trend-index/ai-at-work-is-here-now-comes-the-hard-part (link "Download the full
  report"). The code reads the use question from the PDF at run time, so the PDF must be in `improved/inputs/`. Section 2 of the report lists the
  places searched for other materials.
- **The survey answers** (Edelman Data & Intelligence for Microsoft and LinkedIn, February and March 2024, 31,000 knowledge workers in 31 markets
  and a US metro sample of 2,800): not public, and no route to access is published.

## Running

Python 3 with PyMuPDF. From `improved/`, with the report PDF in `inputs/`:

    python3 test/test_all.py inputs/<report pdf>       # made-up files, 53 checks
    python3 test/plant_errors.py inputs/<report pdf>   # eleven errors planted in copies of the code; a few minutes

The command for a holder of the answers is in `improved/README.md`.
