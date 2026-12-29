# Code for the share of knowledge workers who use generative AI at work, written from the report

The study is the "2024 Work Trend Index Annual Report: AI at Work Is Here. Now Comes the Hard Part" (Microsoft and LinkedIn, 2024). The code goes
from a respondent file of the survey to the shares of page 30 of the report: by market, by region and over all markets. **It has never been run on
the authors' data. It has no result.** What was done and checked: [the report](../IMPROVEMENT-REPORT.md).

## The chain
`code/run_all.py`: completed interviews; knowledge workers as page 27 defines them (full-time employed or self-employed, at a desk); the
national samples (the US metro boost is a switch); use = any answer above "never" to the use question, whose column is found by the question
text read from page 6 of the report PDF; the share by market, the regional means and the pooled share over all responses. Each step is counted.
An answer code that no setting names stops the run.

`code/settings.json` holds every setting; `out/choices.tsv` gives each one its place in the report.

## How to run it on the answers

    python3 code/run_all.py <folder with the report PDF and survey_export.csv> [<output folder>]

Set the column names and answer codes of the export in `code/settings.json` first.

## The tests, on made-up files

    python3 test/test_all.py inputs/<report pdf>
    python3 test/plant_errors.py inputs/<report pdf>

The made-up files are written into a temporary folder. Their people and answers are invented and say nothing about the study.
