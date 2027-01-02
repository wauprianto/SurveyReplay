library(surveyreplayr)
python <- Sys.getenv("SURVEYREPLAY_TEST_PYTHON", unset = "")
if (nzchar(python)) {
    expected_engine <- Sys.getenv("SURVEYREPLAY_TEST_ENGINE_VERSION", unset = "1.1.1")
    stopifnot(expected_engine %in% c("0.2.0b1", "0.2.0rc1", "1.0.0", "1.1.0", "1.1.1", "1.5.0", "1.5.1"))
    fixture <- function(name) system.file("extdata", name, package = "surveyreplayr",
                                          mustWork = TRUE)
    before <- fixture("before.json")
    after <- fixture("after.json")
    data <- fixture("responses.csv")
    expected <- jsonlite::fromJSON(fixture("expected-audit.json"), simplifyVector = FALSE)
    expected_d <- jsonlite::fromJSON(fixture("expected-diff.json"), simplifyVector = FALSE)
    # Version is independently supplied by the test runner; numerical/provenance
    # fixture is otherwise unchanged when checking RC or Stable against Beta schema.
    expected$version <- expected_engine
    expected_d$version <- expected_engine
    d <- replay_diff(before, after, python = python)
    a <- replay_audit(before, after, data, "working", positive = "yes",
                      weight = "weight", python = python)
    stopifnot(identical(a$version, expected_engine),
              identical(d$version, expected_engine),
              identical(d, expected_d),
              is.null(d$result), length(d$changes) == 1,
              identical(a$sha256, expected$sha256),
              isTRUE(all.equal(a, expected, tolerance = 1e-12)),
              abs(a$result$before$estimate - 60) < 1e-12,
              abs(a$result$after$estimate - 200/3) < 1e-12,
              abs(a$result$delta - 20/3) < 1e-12)
    suppressed <- replay_audit(before, after, data, "working", positive = "yes",
              weight = "weight", group = "area", min_group_size = 3, python = python)
    stopifnot(length(suppressed$groups) == 0L, "small_groups" %in% unlist(suppressed$warnings))
    # Ask the engine for a mean, with no positive code.
    mean_report <- replay_audit(before, after, data, "age", python = python)
    stopifnot(mean_report$options$metric == "mean",
              abs(mean_report$result$before$estimate - 18.25) < 1e-12,
              identical(mean_report$result$delta, 0L) ||
                 identical(mean_report$result$delta, 0))
    # File name with shell metacharacters and spaces must remain just a path.
    scratch <- tempfile("r-sdk-integration-")
    stopifnot(dir.create(scratch, mode = "0700"))
    tryCatch({
        odd <- file.path(scratch, "before ; dollar$(literal).json")
        stopifnot(file.copy(before, odd))
        odd_result <- replay_diff(odd, after, python = python)
        stopifnot(identical(odd_result$sha256$before, d$sha256$before))
        killed <- surveyreplayr:::.run_process(python,
            c("-I", "-c", "import time; time.sleep(30)"), scratch, timeout = 1)
        stopifnot(isTRUE(killed$timeout))
    }, finally = unlink(scratch, recursive = TRUE, force = TRUE))
    cat("Actual Python CLI integration passed:", expected_engine, "\n")
} else {
    cat("Python integration not requested; set SURVEYREPLAY_TEST_PYTHON explicitly.\n")
}
