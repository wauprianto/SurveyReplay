\name{replay_diff}
\alias{replay_diff}
\alias{replay_audit}
\title{Compare forms or replay a survey indicator locally}
\description{
Call the tested SurveyReplay Python engine on local form and response snapshots.
The R SDK is an experimental transport and report-validation layer and does
not reimplement statistical calculations.
}
\usage{
replay_diff(before, after,
  python = Sys.getenv("SURVEYREPLAY_PYTHON", unset = ""), timeout = 120)

replay_audit(before, after, data, target, positive = NULL,
  weight = NULL, group = NULL, min_group_size = NULL,
  python = Sys.getenv("SURVEYREPLAY_PYTHON", unset = ""), timeout = 120)
}
\arguments{
  \item{before, after}{Readable local form files in the supported XLSForm or
  JSON format. Each file must be nonempty and at most 16 MiB.}
  \item{data}{Readable local CSV or XLSX response file, subject to the same
  size limit and Python engine constraints.}
  \item{target}{Indicator field name present in both forms, as a string.}
  \item{positive}{Positive response code as a string for a proportion, or
  \code{NULL} for a numeric mean. Do not supply numerical R values; preserve
  exact decimal and leading-zero codes as strings.}
  \item{weight}{Name of the positive weight column, or \code{NULL}.}
  \item{group}{Name of an optional subgroup column, or \code{NULL}. Group
  reports can expose category labels and small counts. Use only appropriate
  non-identifying categories.}
  \item{min_group_size}{Optional whole number from 2 to 100000. Requires a
  group column and asks the engine to suppress all small subgroup reports.}
  \item{python}{Absolute path to a trusted Python 3.11 or newer interpreter
  with SurveyReplay 0.2.0b1, 0.2.0rc1, 1.0.0, 1.1.0 or 1.1.1 already installed. The interpreter is never
  discovered or installed automatically. A virtualenv path may be specified.}
  \item{timeout}{Maximum seconds per external process, between 1 and 600.
  Each call probes the version and separately executes the replay.}
}
\value{
A named list containing the unchanged schema-1 JSON report. In particular,
\code{version}, \code{forms}, \code{sha256}, \code{changes},
\code{warnings}, \code{blocked_by}, \code{groups}, and \code{result} are
preserved. JSON arrays are lists and JSON null is \code{NULL}. For a form
comparison, \code{result} is \code{NULL}; for an audit it includes counts,
estimates, flow, and a possibly withheld \code{delta}. Nonzero exit status,
timeouts, unsupported versions and unexpected report schemas are errors.
}
\details{
The input paths are passed as argument vectors to the configured interpreter
without shell command interpolation. Only the form comparison and replay
commands are exposed; the R SDK does not launch a server, invoke connectors,
or retrieve remote files. The child process runs in a private temporary
directory; its report is read into memory and removed on exit. Logs from the
engine are suppressed to limit inadvertent disclosure of labels and paths.
Review warnings and the input and report contents before sharing. This local
process model is not a sandbox for untrusted Python executables or packages;
it is not a guarantee of anonymization.

The engine compares the same historical records, not causal or design-based
survey inference. It may reject forms that require unsupported rules.
Restricting subgroup output is not a complete disclosure-control system.
}
\examples{
before <- system.file("extdata", "before.json", package = "surveyreplayr")
after <- system.file("extdata", "after.json", package = "surveyreplayr")
data <- system.file("extdata", "responses.csv", package = "surveyreplayr")
stopifnot(file.exists(before), file.exists(after), file.exists(data))
# Only run the engine with an explicitly configured trusted environment.
if (nzchar(Sys.getenv("SURVEYREPLAY_PYTHON"))) {
result <- replay_audit(before, after, data, target = "working",
  positive = "yes", weight = "weight")
  result$result$delta
}
}
