\name{replay_validate}
\alias{replay_validate}
\alias{replay_overview}
\title{Review survey logic and existing aggregate reports}
\description{
Inspect the supported static rules of a local form using an explicitly selected
Python engine, or present an existing aggregate indicator report in base R
without invoking Python.
}
\usage{
replay_validate(form,
  python = Sys.getenv("SURVEYREPLAY_PYTHON", unset = ""), timeout = 120)

replay_overview(report)
}
\arguments{
  \item{form}{Readable local form file of at most 16 MiB.}
  \item{python}{Absolute path to a trusted Python interpreter with SurveyReplay
  1.1.0, 1.1.1, 1.5.0 or 1.5.1 already installed.}
  \item{timeout}{Maximum seconds per external process, between 1 and 600.}
  \item{report}{A schema-1 indicator replay list returned by
  \code{replay_audit}, or decoded using \code{jsonlite::fromJSON} with
  \code{simplifyVector = FALSE}.}
}
\value{
\code{replay_validate} returns the unchanged static diagnostics list, including
the engine version, form hash, supported-subset status, dependencies and issue
codes. Blocked rules are returned as diagnostics rather than a claim of valid
full XLSForm execution. \code{replay_overview} returns a named list with the
engine version, metric, two-row data frame of aggregate counts and estimates,
possibly null delta, comparison availability, whether warnings are present and
whether a comparability gate blocked the report.
}
\details{
The overview checks report shape and documented invariants. It does not
authenticate the report, recalculate estimates or verify the original file
hashes. Missing estimates are represented as \code{NA_real_}. Percentage-scale
indicators remain percentages; mean estimates retain outcome units. No raw
record identifiers, form labels, group labels, issue text or rule text are
copied into the overview. Aggregate counts may nevertheless disclose sensitive
information. Never interpret this view as an anonymization tool. Inspect the
full report and provenance separately before sharing or drawing conclusions.

Logic validation exposes field names and static dependency information,
not respondent-level data. It does not implement full XPath, repeat semantics
or a full ODK runtime. See the engine methodology documentation.
}
\examples{
report <- jsonlite::fromJSON(
  system.file("extdata", "expected-audit.json", package = "surveyreplayr"),
  simplifyVector = FALSE
)
view <- replay_overview(report)
view$summary
stopifnot(abs(view$delta - 20/3) < 1e-12)
\dontrun{
form <- system.file("extdata", "before.json", package = "surveyreplayr")
replay_validate(form)
}
}
