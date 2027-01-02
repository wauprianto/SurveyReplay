library(surveyreplayr)

fixture <- function(name) system.file("extdata", name, package = "surveyreplayr",
                                      mustWork = TRUE)
before <- fixture("before.json")
after <- fixture("after.json")
data <- fixture("responses.csv")
expected_diff <- fixture("expected-diff.json")
expected_audit <- fixture("expected-audit.json")
read_fixture <- function(path) jsonlite::fromJSON(path, simplifyVector = FALSE)
options <- list(target = "working", positive = "yes", weight = "weight",
                group = NULL, min_group_size = NULL)
mock_python <- file.path(R.home("bin"), if (.Platform$OS.type == "windows")
    "Rscript.exe" else "Rscript")

expect_error <- function(expr, pattern) {
    caught <- tryCatch({ force(expr); NULL }, error = identity)
    stopifnot(inherits(caught, "error"), grepl(pattern, conditionMessage(caught)))
}
close <- function(a, b) isTRUE(all.equal(a, b, tolerance = 1e-12))

report_path <- function(args, wd) {
    report <- sub("^--output=", "", args[startsWith(args, "--output=")])
    # Windows tempfile() and dirname() can return different slash spellings.
    # Both existing directories must resolve to the same canonical location.
    stopifnot(length(report) == 1L, identical(basename(report), "report.json"),
              identical(normalizePath(dirname(report), winslash = "/", mustWork = TRUE),
                        normalizePath(wd, winslash = "/", mustWork = TRUE)))
    report
}

# Mock transport validates arguments and writes the exact checked-in fixture.
# No subprocess, network, installation or user environment mutation.
log <- new.env(parent = emptyenv())
runner <- function(python, args, wd, timeout, probe = FALSE) {
    stopifnot(identical(python, mock_python), dir.exists(wd),
              identical(args[1:5], c("-I", "-X", "utf8", "-m", "surveyreplay")))
    log$dir <- wd
    if (probe) {
        stopifnot(identical(args[6L], "--version"))
        return(list(timeout = FALSE, status = 0L, stdout = "surveyreplay 0.2.0b1\n"))
    }
    log$args <- args
    report <- report_path(args, wd)
    source <- if (args[6L] == "diff") expected_diff else expected_audit
    stopifnot(file.copy(source, report))
    list(status = 0L, timeout = FALSE)
}

r <- surveyreplayr:::.invoke("diff", before, after, python = mock_python,
                           timeout = 1, runner = runner)
stopifnot(is.null(r$result), r$schema == 1, length(r$changes) == 1,
          !dir.exists(log$dir))
r <- surveyreplayr:::.invoke("run", before, after, data, options,
                           python = mock_python, timeout = 1, runner = runner)
stopifnot(close(r$result$before$estimate, 60),
          close(r$result$after$estimate, 200/3), close(r$result$delta, 20/3),
          r$result$n == 4, r$result$flow$left == 2, !dir.exists(log$dir),
          identical(log$args[7:9], c(before, after, data)),
          "--target=working" %in% log$args, "--positive=yes" %in% log$args)

# Option values are passed literally even if they look like options or shell syntax.
opts <- options
opts$target <- "--help; echo never"
attack_runner <- function(python, args, wd, timeout, probe = FALSE) {
    if (probe) return(runner(python, args, wd, timeout, probe))
    log$dir <- wd
    stopifnot("--target=--help; echo never" %in% args,
              !("--help" %in% args))
    report <- report_path(args, wd)
    x <- read_fixture(expected_audit)
    x$options$target <- opts$target
    jsonlite::write_json(x, report, auto_unbox = TRUE, null = "null", digits = NA)
    list(status = 0L, timeout = FALSE)
}
r <- surveyreplayr:::.invoke("run", before, after, data, opts,
                           python = mock_python, timeout = 1, runner = attack_runner)
stopifnot(identical(r$options$target, opts$target), !dir.exists(log$dir))

# Exact version allowlist: an RC or Stable probe and matching report are
# accepted; a Beta report from a different probe cannot assume that identity.
rc_runner <- function(python, args, wd, timeout, probe = FALSE, mismatch = FALSE,
                      version = "0.2.0rc1") {
    if (probe) return(list(status = 0L, timeout = FALSE,
                           stdout = paste0("surveyreplay ", version, "\n")))
    out <- runner(python, args, wd, timeout, probe)
    report <- report_path(args, wd)
    if (!mismatch) {
        x <- read_fixture(report)
        x$version <- version
        jsonlite::write_json(x, report, auto_unbox = TRUE, null = "null", digits = NA)
    }
    out
}
r <- surveyreplayr:::.invoke("run", before, after, data, options, python = mock_python,
                           timeout = 1, runner = rc_runner)
stopifnot(identical(r$version, "0.2.0rc1"), close(r$result$delta, 20/3))
rc_mismatch <- function(python, args, wd, timeout, probe = FALSE) {
    rc_runner(python, args, wd, timeout, probe, mismatch = TRUE)
}
expect_error(surveyreplayr:::.invoke("run", before, after, data, options,
    python = mock_python, timeout = 1, runner = rc_mismatch), "invalid report schema")
stopifnot(!dir.exists(log$dir))

stable_runner <- function(python, args, wd, timeout, probe = FALSE) {
    rc_runner(python, args, wd, timeout, probe, version = "1.0.0")
}
r <- surveyreplayr:::.invoke("run", before, after, data, options, python = mock_python,
                           timeout = 1, runner = stable_runner)
stopifnot(identical(r$version, "1.0.0"), close(r$result$delta, 20/3))
stable_mismatch <- function(python, args, wd, timeout, probe = FALSE) {
    rc_runner(python, args, wd, timeout, probe, mismatch = TRUE, version = "1.0.0")
}
expect_error(surveyreplayr:::.invoke("run", before, after, data, options,
    python = mock_python, timeout = 1, runner = stable_mismatch), "invalid report schema")
stopifnot(!dir.exists(log$dir))


innovation_runner <- function(python, args, wd, timeout, probe = FALSE) {
    rc_runner(python, args, wd, timeout, probe, version = "1.1.0")
}
r <- surveyreplayr:::.invoke("run", before, after, data, options, python = mock_python,
                           timeout = 1, runner = innovation_runner)
stopifnot(identical(r$version, "1.1.0"), close(r$result$delta, 20/3))
innovation_mismatch <- function(python, args, wd, timeout, probe = FALSE) {
    rc_runner(python, args, wd, timeout, probe, mismatch = TRUE, version = "1.1.0")
}
expect_error(surveyreplayr:::.invoke("run", before, after, data, options,
    python = mock_python, timeout = 1, runner = innovation_mismatch), "invalid report schema")
stopifnot(!dir.exists(log$dir))

patch_runner <- function(python, args, wd, timeout, probe = FALSE) {
    rc_runner(python, args, wd, timeout, probe, version = "1.1.1")
}
r <- surveyreplayr:::.invoke("run", before, after, data, options, python = mock_python,
                           timeout = 1, runner = patch_runner)
stopifnot(identical(r$version, "1.1.1"), close(r$result$delta, 20/3))
patch_mismatch <- function(python, args, wd, timeout, probe = FALSE) {
    rc_runner(python, args, wd, timeout, probe, mismatch = TRUE, version = "1.1.1")
}
expect_error(surveyreplayr:::.invoke("run", before, after, data, options,
    python = mock_python, timeout = 1, runner = patch_mismatch), "invalid report schema")
stopifnot(!dir.exists(log$dir))

# Exact 1.5.0 and 1.5.1 are accepted only when response and probe agree.
# Reject mismatches in either direction and unreviewed neighbouring versions.
candidate_runner <- function(python, args, wd, timeout, probe = FALSE) {
    rc_runner(python, args, wd, timeout, probe, version = "1.5.0")
}
r <- surveyreplayr:::.invoke("run", before, after, data, options,
    python = mock_python, timeout = 1, runner = candidate_runner)
stopifnot(identical(r$version, "1.5.0"), close(r$result$delta, 20/3),
          !dir.exists(log$dir))
cross_runner <- function(probe_version, report_version) {
    force(probe_version); force(report_version)
    function(python, args, wd, timeout, probe = FALSE) {
        if (probe) return(list(timeout = FALSE, status = 0L,
                       stdout = paste0("surveyreplay ", probe_version, "\n")))
        rc_runner(python, args, wd, timeout, probe, version = report_version)
    }
}
r <- surveyreplayr:::.invoke("run", before, after, data, options,
    python = mock_python, timeout = 1, runner = cross_runner("1.5.1", "1.5.1"))
stopifnot(identical(r$version, "1.5.1"), close(r$result$delta, 20/3),
          !dir.exists(log$dir))
for (pair in list(c("1.5.0", "1.1.1"), c("1.1.1", "1.5.0"),
                  c("1.5.0", "1.5.1"), c("1.5.1", "1.5.0"),
                  c("1.1.1", "1.5.1"), c("1.5.1", "1.1.1"))) {
    expect_error(surveyreplayr:::.invoke("run", before, after, data, options,
         python = mock_python, timeout = 1, runner = cross_runner(pair[[1]], pair[[2]])),
         "invalid report schema")
    stopifnot(!dir.exists(log$dir))
}
future_15 <- cross_runner("1.5.2", "1.5.2")
expect_error(surveyreplayr:::.invoke("diff", before, after, python = mock_python,
     timeout = 1, runner = future_15), "Other engine versions")
stopifnot(!dir.exists(log$dir))

# Wrong engine version, failed/timeout subprocess and malformed output fail closed.
bad_version <- function(python, args, wd, timeout, probe = FALSE) {
    log$dir <- wd
    stopifnot(probe)
    list(status = 0L, timeout = FALSE, stdout = "surveyreplay 0.1.0a3\n")
}
expect_error(surveyreplayr:::.invoke("diff", before, after, python = mock_python,
    timeout = 1, runner = bad_version), "Other engine versions")
stopifnot(!dir.exists(log$dir))

future_version <- function(python, args, wd, timeout, probe = FALSE) {
    log$dir <- wd
    stopifnot(probe)
    list(status = 0L, timeout = FALSE, stdout = "surveyreplay 1.1.2\n")
}
expect_error(surveyreplayr:::.invoke("diff", before, after, python = mock_python,
    timeout = 1, runner = future_version), "Other engine versions")
stopifnot(!dir.exists(log$dir))
bad_status <- function(python, args, wd, timeout, probe = FALSE) {
    if (probe) return(runner(python, args, wd, timeout, probe))
    log$dir <- wd
    list(status = 2L, timeout = FALSE, stderr = "do not disclose secret data")
}
expect_error(surveyreplayr:::.invoke("diff", before, after, python = mock_python,
    timeout = 1, runner = bad_status), "no report")
stopifnot(!dir.exists(log$dir))
timed_out <- function(python, args, wd, timeout, probe = FALSE) {
    if (probe) return(runner(python, args, wd, timeout, probe))
    log$dir <- wd
    list(status = NA_integer_, timeout = TRUE)
}
expect_error(surveyreplayr:::.invoke("diff", before, after, python = mock_python,
    timeout = 1, runner = timed_out), "timeout")
stopifnot(!dir.exists(log$dir))
bad_json <- function(python, args, wd, timeout, probe = FALSE) {
    if (probe) return(runner(python, args, wd, timeout, probe))
    log$dir <- wd
    report <- report_path(args, wd)
    writeLines("not JSON", report)
    list(status = 0L, timeout = FALSE)
}
expect_error(surveyreplayr:::.invoke("diff", before, after, python = mock_python,
    timeout = 1, runner = bad_json), "valid JSON")
stopifnot(!dir.exists(log$dir))

# Shape/structure checks, including report provenance and paired conservation.
x <- read_fixture(expected_audit)
x$schema <- "1"
expect_error(surveyreplayr:::.validate_report(x, "run", options, "0.2.0b1"), "invalid report schema")
x <- read_fixture(expected_audit)
x$sha256$data <- "wrong"
expect_error(surveyreplayr:::.validate_report(x, "run", options, "0.2.0b1"), "invalid report schema")
x <- read_fixture(expected_audit)
x$result$flow$left <- 3L
expect_error(surveyreplayr:::.validate_report(x, "run", options, "0.2.0b1"), "invalid report schema")

# Input rejection occurs before external work.
expect_error(replay_diff("https://example.invalid/form", after, python = mock_python), "local file")
expect_error(replay_diff(dirname(before), after, python = mock_python), "regular file")
expect_error(replay_diff(before, after, python = "python"), "absolute path")
expect_error(replay_diff(before, after, python = mock_python, timeout = Inf), "timeout")
expect_error(replay_audit(before, after, data, target = "working",
    positive = 1, python = mock_python), "positive must")
expect_error(replay_audit(before, after, data, target = "working",
    positive = " yes ", python = mock_python), "whitespace")
expect_error(replay_audit(before, after, data, target = "working",
    group = "area", min_group_size = 2.5, python = mock_python), "whole number")
expect_error(replay_audit(before, after, data, target = "working",
    min_group_size = 4, python = mock_python), "requires group")

cat("Offline R SDK tests passed.\n")
