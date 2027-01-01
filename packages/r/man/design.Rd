\name{replay_estimate}
\alias{replay_estimate}
\alias{replay_poststratify}
\title{Experimental local survey-design estimation and post-stratification}
\usage{
replay_estimate(values, weights, strata, psu, unit_ids,
  design, metric = "mean", weight_type = "sampling",
  python = Sys.getenv("SURVEYREPLAY_PYTHON", unset = ""),
  timeout = 120)

replay_poststratify(weights, cells, unit_ids, population_totals,
  min_cell_size = 2,
  python = Sys.getenv("SURVEYREPLAY_PYTHON", unset = ""),
  timeout = 120)
}
\arguments{
  \item{values}{Complete finite numeric outcomes; explicit 0/1 for proportions.}
  \item{weights}{Positive finite numeric weights, in input order.}
  \item{strata}{Character vector declaring independent strata.}
  \item{psu}{Character vector declaring primary sampling units nested in strata.}
  \item{unit_ids}{Unique character identifiers, in input order.}
  \item{design}{Required explicit declaration: "with_replacement_ultimate_psu".}
  \item{metric}{"mean" or "proportion" (fraction from 0 to 1).}
  \item{weight_type}{Only "sampling"; calibrated weights are not supported.}
  \item{cells}{Character vector of exhaustive post-stratification cells.}
  \item{population_totals}{Numeric vector named by cell, with positive totals.}
  \item{min_cell_size}{Minimum sample count per cell, at least two.}
  \item{python}{Absolute path to a trusted Python interpreter with exactly
    SurveyReplay 1.1.0 or 1.1.1 installed. No automatic installation.}
  \item{timeout}{Timeout per local subprocess in seconds, from 1 to 600.}
}
\value{A nested list with exact bridge schema, engine version, operation and
result. The result is experimental, includes limitations, and for
post-stratification contains weights in original input order.}
\description{Invoke the same local Python engine without shell commands or
independent statistical calculations in the R wrapper.}
\details{The estimator uses a with-replacement ultimate-PSU variance
approximation. Explicit fixed inverse-inclusion-probability sampling weights,
independent strata and at least two sampled PSUs per stratum are required.
Missing outcomes, duplicate analysis units, FPC, multi-stage variance
components, domains and calibration-adjusted uncertainty are unsupported.
No confidence interval is returned. Few degrees of freedom and zero variance
require caution. Post-stratification cannot guarantee representativeness or
correct nonresponse bias. Do not pass calibrated weights to the estimator as
fixed sampling weights. Per-unit adjusted weights are not anonymous.
Input values are R numeric values, not arbitrary exact decimal strings.
Only synthetic or appropriately protected local data should be used for tests.
No network call, runtime install, or OS-level sandbox is provided.}

\examples{
values <- c(1, 3, 5, 7, 2, 4, 6, 8)
weights <- c(1, 2, 1, 2, 2, 1, 2, 1)
strata <- rep(c("a", "b"), each = 4)
psu <- rep(c("p", "p", "q", "q"), 2)
units <- as.character(seq_along(values))
# The finite synthetic reference is available even without Python.
stopifnot(weighted.mean(values, weights) == 4.5)
if (nzchar(Sys.getenv("SURVEYREPLAY_PYTHON"))) {
  estimate <- replay_estimate(values, weights, strata, psu, units,
    design = "with_replacement_ultimate_psu")
  estimate$result$estimate
  calibrated <- replay_poststratify(c(1, 2, 4, 6), c("a", "a", "b", "b"),
    as.character(1:4), c(a = 30, b = 50))
  unlist(calibrated$result$weights)
}
}
