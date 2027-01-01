# Field guide

[Bahasa Indonesia](guide.id.md) · [Installation](../README.md#try-it-locally) · [Methods](methods.en.md)

## Prepare a comparison

1. Choose one baseline wave. Keep the original and revised XLSForms as separate files. Confirm the same unit of observation, e.g. one row per person.
2. Export original answers using **field names and stored choice codes**. Preserve leading zeros as text. Keep multi-select codes in one space-separated column. Retain the original data untouched.
3. Select a target present in both forms. Use one positive code for a percentage, or leave it empty for an integer, decimal or numeric calculated mean. Pick a fixed, positive weight column only if appropriate for the intended population.
4. Run a form comparison first. A rename appears as a deletion and addition. Review translations, coding, group paths and assumptions before matching renamed data on a separate, documented copy.
5. Run the replay. Check the eligibility flow, then the valid denominator, warnings and missing-outcome bounds. Resolve causes of missingness before using a difference in a report.

## Browser workspace

Run `surveyreplay studio --port 8765`. Open [the local workspace](http://127.0.0.1:8765/). No service uploads or analytics are involved.

- **Example** recalculates a fictional youth survey as the age floor varies from 15 to 24. Area A/B and weights are synthetic. Download the examples to reproduce the default 15 vs 18 comparison.
- **My files** accepts two questionnaires. Leave the response file and indicator settings blank for a structure-only comparison. With the example files, use `working` and `yes`. Optional columns are `weight` and `area`.
- Click **Run replay** and export HTML, JSON or PDF. The example marker applies to the built-in scenario. Files you load yourself are treated as user inputs, including reloaded examples. The original and revised counts below a weighted estimate are unweighted. Check the weight sums in the audit.
- A fresh file selection disables stale exports. No history is retained by the application. Browser downloads and local files persist until removed. Do not expose Studio on the public internet.

## Files

| Input | Requirements |
|---|---|
| XLSForm | Unencrypted `.xlsx`, sheet `survey` with `name` and `type`. `choices` uses `list_name`, `name` and label columns. Optional `settings` stores one `form_id` and `version`. Use expression text, not Excel formulas. |
| JSON form | A `survey` array of flat objects with optional `choices` array and `settings` object. See [before](../examples/before.json) and [after](../examples/after.json). |
| Responses | UTF-8 CSV/TSV with a header, or the first worksheet of an XLSX. Comma, semicolon or tab is selected using the first logical quoted header; ambiguous delimiter candidates or malformed quotes and inconsistent row widths are rejected. Use simple unique headers. Physical blank separator lines are skipped, but explicit rectangular missing records are counted; surrounding whitespace is stripped. Unsupported control characters and unpaired Unicode surrogates fail closed. |
| Mapping | Use bare names, or complete group paths separated by `/`, `-` or `.`. Ambiguous matches fail. Give weight and group columns their exact exported headers. No automatic merging or deduplication. |

Each input is limited to 16 MiB. XLSX files allow 64 MiB expanded, 1,500 members, 512 columns and one million actual grid cells. Limits are 1,000 named fields, 10,000 rows per form sheet, 100,000 response rows and 50 groups. Use modest local files. Duplicate normalized sheet titles/headers and lossy Excel fractional numeric tokens are rejected; write precision-sensitive values as literal text. Replay is additionally capped at ten million planned node evaluations. Actual memory and run time depend on data width and rule complexity.

## CLI and Python

```sh
surveyreplay diff examples/before.json examples/after.json --format json
surveyreplay examples local/study
surveyreplay run local/study/before.xlsx local/study/after.xlsx local/study/responses.csv --target working --positive yes --group area --weight weight --format html -o out/review.html
surveyreplay demo --format pdf --lang en -o out/example.pdf
surveyreplay --help
```

The CLI accepts `text` (default), `html`, `json` or `pdf`. `--lang en` and `--lang id` select rendered report text. JSON keys, diagnostics and command flags stay in English. Use a new output path each time. PDF requires `--output` and the PDF or Studio extra. PDF uses Latin fonts and escapes unsupported characters. Use HTML to preserve all scripts.

Exit code **0** means completion. **1** is a requested review signal from `--fail-on change` (any tracked change), `critical` (field removal, type, choices or filter change), or `warning` (report warning). **2** means invalid input or a file error. For a stricter check, run both a diff and a replay. A label edit can hold the estimate difference even when the structure check alone is not critical.

```python
from surveyreplay import audit, load_form, compare
from surveyreplay.reports import render

a = load_form("examples/before.json")
b = load_form("examples/after.json")
assert compare(a, b)[0]["change"] == "relevant"
report = audit("examples/before.json", "examples/after.json",
               "local/study/responses.csv", target="working", positive="yes")
print(report["result"]["flow"])
with open("local/study/replay.html", "xb") as output:
    output.write(render(report, "html", "en"))
```

`audit` accepts paths or raw bytes. `load_form` also accepts a dictionary. `render` returns bytes. Catch `surveyreplay.ReplayError` for a validation failure and `OSError` for file errors. Keep the source files to reproduce results. A report does not include individual answers for replay.

## Optional server downloads

Only run these commands for a server and project you are authorized to read. Set the indicated environment variable using a secure local secret manager. Never put a token in a URL, shell argument, notebook, issue or repository. The code performs HTTPS GETs to the host you give it. Confirm the host first. Redirects are rejected.

**KoboToolbox** — save a synchronous export with XML field names and choice codes. Obtain the asset and export settings IDs from `data_url_csv`. Supply `KOBO_TOKEN`. Keep copies of each XLSForm separately. The saved export can refresh, so retain a dated snapshot.

```sh
surveyreplay kobo --host https://kf.kobotoolbox.org --asset ASSET_UID --export-id EXPORT_UID -o local/kobo.csv
```

**ODK Central** — set `ODK_TOKEN` to a valid bearer session token. Replace the example origin and IDs. `--form-version` retrieves that version's XLSX if it was uploaded as an XLSX. Without it the command retrieves the root submissions CSV. It may contain several versions. Filter to the correct baseline outside SurveyReplay.

```sh
surveyreplay odk --host https://central.example.org --project 7 --form youth --form-version 1 -o local/v1.xlsx
surveyreplay odk --host https://central.example.org --project 7 --form youth --form-version 2 -o local/v2.xlsx
surveyreplay odk --host https://central.example.org --project 7 --form youth -o local/central.csv
```

These adapters are tested using mocked responses. Validate the first download against a manual export. No live accounts, repeat tables, managed encryption, attachments or write operations are part of the test suite.

### References

[Kobo synchronous exports](https://support.kobotoolbox.org/synchronous_exports.html) · [Kobo API](https://support.kobotoolbox.org/api.html) · [ODK form versions](https://docs.getodk.org/central-api-form-management/) · [ODK submissions](https://docs.getodk.org/central-api-submission-management/) · [ODK logic](https://docs.getodk.org/form-logic/) · [XLSForm](https://xlsform.org/en/)

Use `--min-group-size 5` with `--group` to withhold an entire subgroup breakdown when any reviewed small cell is present. The total report and form labels remain sensitive. The read-only HTTPS connector checks an approximate 60-second total budget between operations, with at most 40-second socket timeouts; DNS/handshake blocking cannot be forcibly interrupted, so apply an independent process deadline for a hard total limit.
