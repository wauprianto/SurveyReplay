library(surveyreplayr)
ns <- asNamespace("surveyreplayr")
stopifnot(identical(ns$.design_engines, c("1.1.0", "1.1.1", "1.5.0", "1.5.1")))
fails <- function(expr) inherits(try(force(expr), silent = TRUE), "try-error")
y <- c(1,3,5,7,2,4,6,8)
w <- c(1,2,1,2,2,1,2,1)
h <- rep(c("a","b"), each = 4)
p <- rep(c("p","p","q","q"), 2)
u <- as.character(seq_along(y))
d <- "with_replacement_ultimate_psu"

# Input validation precedes the invocation of any trusted executable.
stopifnot(fails(replay_estimate(y[-1], w, h, p, u, d, python = "")),
          fails(replay_estimate(c(y[-1], NA), w, h, p, u, d, python = "")),
          fails(replay_estimate(y, w, h, p, u, "unknown", python = "")),
          fails(replay_estimate(y, w, h, p, u, d, weight_type = "calibrated", python = "")),
          fails(replay_poststratify(c(1, 2), c("a","a"), c("1","2"),
                                   c(a=1, a=2), python = "")))

# Validate the envelope and strict output shape independently of Python.
request <- list(values = as.list(y), weights = as.list(w),
                metric = jsonlite::unbox("mean"))
result <- list(method = "ratio_taylor_wr_ultimate_psu", status = "experimental",
               metric = "mean", scale = "outcome_units", estimate = 4.5,
               variance = 2, standard_error = sqrt(2), design_df = 2,
               n_units = 8, n_strata = 2, n_psu = 4, sum_weights = 12,
               confidence_interval = NULL,
               assumptions = list(sampling_weights = "fixed inverse inclusion probabilities",
                   strata = "independent", variance = d,
                   finite_population_correction = "none", missing = "reject",
                   analysis_units = "unique complete sample units"),
               warnings = list("Synthetic warning"))
stopifnot(isTRUE(ns$.validate_design_result(result, "estimate", request)))
bad <- result; bad$variance <- -1
stopifnot(fails(ns$.validate_design_result(bad, "estimate", request)))
bad <- result; bad$unit_ids <- as.list(u)
stopifnot(fails(ns$.validate_design_result(bad, "estimate", request)))
bad <- result; bad$confidence_interval <- list(0, 1)
stopifnot(fails(ns$.validate_design_result(bad, "estimate", request)))
bad <- result; bad$n_psu <- 1
stopifnot(fails(ns$.validate_design_result(bad, "estimate", request)))
bad <- result; bad$metric <- list("mean")
stopifnot(fails(ns$.validate_design_result(bad, "estimate", request)))

# The mocked runner checks fixed argv, version gate, path containment and
# cleanup after success and failure; no shell or Python is needed.
fake <- normalizePath(file.path(R.home("bin"), if (.Platform$OS.type == "windows") "R.exe" else "R"),
                      winslash = "/", mustWork = TRUE)
record_dir <- NULL
calls <- 0L
runner <- function(python, args, wd, timeout, probe = FALSE,
                   version = "1.1.0", report_version = version) {
    calls <<- calls + 1L
    record_dir <<- wd
    if (probe) {
        stopifnot(identical(args, c("-I","-X","utf8","-m","surveyreplay","--version")))
        return(list(timeout = FALSE, status = 0L, stdout = paste("surveyreplay", version)))
    }
    stopifnot(length(args) == 7L, args[[5L]] == "estimate",
              basename(args[[4L]]) == "design.py",
              basename(args[[6L]]) == "request.json", basename(args[[7L]]) == "report.json",
              normalizePath(dirname(args[[6L]]), winslash = "/") ==
                  normalizePath(wd, winslash = "/"))
    req <- jsonlite::fromJSON(args[[6L]], simplifyVector = FALSE)
    stopifnot(is.list(req$values), length(req$values) == 8,
              req$metric == "mean")
    jsonlite::write_json(list(schema = 1L, version = report_version,
                  operation = "estimate", result = result), args[[7L]],
                  auto_unbox = TRUE, null = "null")
    list(timeout = FALSE, status = 0L)
}
# R.exe or R script is a stand-in used only in the mock, never executed.
mocked <- ns$.design_invoke("estimate", request, fake, 2, runner)
stopifnot(mocked$result$estimate == 4.5, calls == 2L, !dir.exists(record_dir))
candidate_runner <- function(python, args, wd, timeout, probe = FALSE) {
    runner(python, args, wd, timeout, probe, version = "1.1.1")
}
candidate_mismatch <- function(python, args, wd, timeout, probe = FALSE) {
    runner(python, args, wd, timeout, probe, version = "1.1.1", report_version = "1.1.0")
}
mocked <- ns$.design_invoke("estimate", request, fake, 2, candidate_runner)
stopifnot(mocked$version == "1.1.1", !dir.exists(record_dir),
          fails(ns$.design_invoke("estimate", request, fake, 2, candidate_mismatch)),
          !dir.exists(record_dir))
candidate_15 <- function(python, args, wd, timeout, probe = FALSE) {
    runner(python, args, wd, timeout, probe, version = "1.5.0")
}
mocked <- ns$.design_invoke("estimate", request, fake, 2, candidate_15)
stopifnot(mocked$version == "1.5.0", !dir.exists(record_dir))
candidate_151 <- function(python, args, wd, timeout, probe = FALSE) {
    runner(python, args, wd, timeout, probe, version = "1.5.1")
}
mocked <- ns$.design_invoke("estimate", request, fake, 2, candidate_151)
stopifnot(mocked$version == "1.5.1", !dir.exists(record_dir))
for (pair in list(c("1.5.0", "1.1.1"), c("1.1.1", "1.5.0"),
                  c("1.5.0", "1.5.1"), c("1.5.1", "1.5.0"),
                  c("1.1.1", "1.5.1"), c("1.5.1", "1.1.1"))) {
    cross <- local({
        v <- pair[[1]]; report_v <- pair[[2]]
        function(python, args, wd, timeout, probe = FALSE) {
            runner(python, args, wd, timeout, probe, version = v, report_version = report_v)
        }
    })
    stopifnot(fails(ns$.design_invoke("estimate", request, fake, 2, cross)),
              !dir.exists(record_dir))
}
wrong <- function(python, args, wd, timeout, probe = FALSE) {
    record_dir <<- wd
    stopifnot(probe)
    list(timeout = FALSE, status = 0L, stdout = "surveyreplay 1.0.0")
}
stopifnot(fails(ns$.design_invoke("estimate", request, fake, 2, wrong)),
          !dir.exists(record_dir))
future <- function(python, args, wd, timeout, probe = FALSE) {
    record_dir <<- wd
    stopifnot(probe)
    list(timeout = FALSE, status = 0L, stdout = "surveyreplay 1.5.2")
}
stopifnot(fails(ns$.design_invoke("estimate", request, fake, 2, future)),
          !dir.exists(record_dir))
cat("Offline design input, result, version and temporary cleanup checks passed.\n")

python <- Sys.getenv("SURVEYREPLAY_TEST_PYTHON", unset = "")
expected_engine <- Sys.getenv("SURVEYREPLAY_TEST_ENGINE_VERSION", unset = "")
if (nzchar(python) && expected_engine %in% c("1.1.0", "1.1.1", "1.5.0", "1.5.1")) {
    r <- replay_estimate(y, w, h, p, u, d, python = python)
    # Independent analytic reference; R survey 4.4.2 also validates these
    # synthetic values when run outside the package dependency set.
    # Independent base-R ratio linearization reference from weighted PSU
    # scores, grouped within strata. No use of SurveyReplay in this reference.
    ref_mean <- sum(y * w) / sum(w)
    scores <- aggregate((y - ref_mean) * w / sum(w), list(h, p), sum)
    ref_variance <- sum(vapply(split(scores$x, scores$Group.1),
        function(x) length(x) * stats::var(x), numeric(1L)))
    stopifnot(ref_mean == 4.5, abs(ref_variance - 2) < 1e-12,
              abs(r$result$estimate - ref_mean) < 1e-12,
              abs(r$result$variance - ref_variance) < 1e-12)
    stopifnot(r$version == expected_engine, r$result$estimate == 4.5,
              r$result$variance == 2, abs(r$result$standard_error - sqrt(2)) < 1e-12,
              r$result$design_df == 2, r$result$n_psu == 4, r$result$n_strata == 2,
              r$result$sum_weights == 12, is.null(r$result$confidence_interval))
    b <- replay_estimate(c(0,0,1,1,0,1,1,1), w, h, p, u, d,
                         metric = "proportion", python = python)
    stopifnot(abs(b$result$estimate - 7/12) < 1e-12,
              abs(b$result$variance - 13/144) < 1e-12,
              b$result$scale == "fraction")
    c1 <- replay_poststratify(c(1,2,4,6), rep(c("private-A","private-B"), each = 2),
          as.character(1:4), c("private-A" = 30, "private-B" = 50), python = python)
    stopifnot(all(unlist(c1$result$weights) == c(10,20,20,30)),
              c1$result$sum_weights_before == 13, c1$result$sum_weights_after == 80,
              c1$result$max_relative_cell_error == 0,
              identical(c1$result$calibration_variance_supported, FALSE),
              !grepl("private-A", jsonlite::toJSON(c1, auto_unbox = TRUE)))
    stopifnot(fails(replay_estimate(y, w, h, rep("p",8), u, d, python = python)),
              fails(replay_estimate(y, w, h, p, rep("duplicate",8), d, python = python)),
              fails(replay_poststratify(c(1,2,4,6), c("a","a","a","b"),
                        as.character(1:4), c(a=30,b=50), python = python)))
    cat("Actual Python experimental design integration passed:", expected_engine, "\n")
} else {
    cat("Experimental design integration not requested for this engine.\n")
}
