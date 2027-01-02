\name{surveyreplayr-package}
\alias{surveyreplayr-package}
\alias{surveyreplayr}
\docType{package}
\title{Local survey form auditing and indicator replay}
\description{
An experimental R interface to the 'SurveyReplay' Python engine. It compares
survey form revisions and replays indicators over the same historical records.
A separately gated experimental interface exposes design-aware estimates and
post-stratified weights. There is no independent R statistical engine.
}
\details{
\itemize{
\item \code{\link{replay_validate}} inspects supported form rules without responses.
\item \code{\link{replay_overview}} presents a saved aggregate report without Python.
\item \code{\link{replay_diff}} compares local form snapshots.
\item \code{\link{replay_audit}} replays a historical response indicator.
\item \code{\link{replay_estimate}} calculates a limited design-based aggregate.
\item \code{\link{replay_poststratify}} computes local per-unit adjusted weights.
}
Provide an absolute path to a trusted Python interpreter containing an exact
supported version of 'SurveyReplay'. The package does not install or discover
Python, start a server, or retrieve remote data. Original replay and experimental
survey-design operations have different version gates and statistical meanings.
See the vignette via \code{vignette("local-replay", package = "surveyreplayr")}
for reproducible synthetic examples and limitations.
}
\seealso{\code{\link{replay_diff}}, \code{\link{replay_estimate}}}
