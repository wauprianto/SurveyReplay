library(surveyreplayr)
fixture <- function(name) system.file("extdata", name, package = "surveyreplayr",
                                      mustWork = TRUE)
expect_error <- function(expr, pattern) {
    caught <- tryCatch({ force(expr); NULL }, error = identity)
    stopifnot(inherits(caught, "error"), grepl(pattern, conditionMessage(caught)))
}
close <- function(a, b) isTRUE(all.equal(a, b, tolerance = 1e-12))

original <- jsonlite::fromJSON(fixture("expected-audit.json"), simplifyVector = FALSE)
overview <- replay_overview(original)
stopifnot(identical(overview$summary$scenario, c("before", "after")),
          identical(overview$summary$eligible, c(4, 2)),
          close(overview$summary$estimate, c(60, 200/3)),
          close(overview$delta, 20/3), overview$comparison_available,
          !overview$warnings_present, !overview$blocked,
          !any(c("groups", "sha256", "forms", "changes", "options") %in% names(overview)))
blocked <- original
blocked$blocked_by <- list("synthetic_gate")
blocked$result["delta"] <- list(NULL)
view <- replay_overview(blocked)
stopifnot(view$blocked, !view$comparison_available, is.null(view$delta))
bad <- blocked
bad$result$delta <- 1
expect_error(replay_overview(bad), "invalid report schema")
expect_error(replay_overview(list()), "schema-1")
bad <- original
bad$options$target <- c(working = "working")
expect_error(replay_overview(bad), "nonempty character scalar")

# Strict argument boundaries fail before Python starts.
expect_error(replay_validate(fixture("before.json"), python = "untrusted", timeout = 1),
             "absolute path")
expect_error(replay_audit(fixture("before.json"), fixture("after.json"),
                          fixture("responses.csv"), target = matrix("working")),
             "nonempty character scalar")
expect_error(surveyreplayr:::.timeout(1 + 1i), "timeout")
expect_error(surveyreplayr:::.group_size(2 + 1i, "area"), "min_group_size")
expect_error(surveyreplayr:::.design_numbers(1 + 1i, "weights"), "finite numeric")

# No external processes even for these mocked logic reports.
mock_python <- file.path(R.home("bin"), if (.Platform$OS.type == "windows")
    "Rscript.exe" else "Rscript")
log <- new.env(parent = emptyenv())
valid <- list(schema = 1L, version = "1.1.1", form_sha256 = paste(rep("0",64), collapse = ""),
              status = "supported_subset", field_count = 2L,
              dependencies = list(age = list(), working = list("age")),
              issues = list(), full_xpath = FALSE)
probe_version <- "1.1.1"
runner <- function(python, args, wd, timeout, probe = FALSE) {
    log$dir <- wd
    stopifnot(identical(python, mock_python),
              identical(args[seq_len(5)], c("-I","-X","utf8","-m","surveyreplay")))
    if (probe) return(list(timeout = FALSE, status = 0L, stdout = paste0("surveyreplay ", probe_version, "\n")))
    stopifnot(args[[6L]] == "validate-logic", identical(normalizePath(args[[7L]], winslash = "/", mustWork = TRUE),
                        normalizePath(fixture("before.json"), winslash = "/", mustWork = TRUE)))
    output <- sub("^--output=", "", args[[8L]])
    jsonlite::write_json(valid, output, auto_unbox = TRUE, null = "null")
    list(timeout = FALSE, status = 0L)
}
# JSON arrays intentionally use list() even for one entry.
run <- function() surveyreplayr:::.logic_invoke(fixture("before.json"), mock_python,
                                                1, runner = runner)
result <- run()
stopifnot(result$status == "supported_subset", !dir.exists(log$dir))
valid$version <- "1.1.0"
expect_error(run(), "invalid logic report schema|unexpected logic report schema")
stopifnot(!dir.exists(log$dir))
valid$version <- "1.5.0"
expect_error(run(), "invalid logic report schema|unexpected logic report schema")
stopifnot(!dir.exists(log$dir))
probe_version <- "1.5.0"
stopifnot(run()$version == "1.5.0", !dir.exists(log$dir))
valid$version <- "1.1.1"
expect_error(run(), "invalid logic report schema|unexpected logic report schema")
stopifnot(!dir.exists(log$dir))
valid$version <- "1.5.0"
probe_version <- "1.5.1"
expect_error(run(), "invalid logic report schema|unexpected logic report schema")
stopifnot(!dir.exists(log$dir))
valid$version <- "1.5.1"
stopifnot(run()$version == "1.5.1", !dir.exists(log$dir))
probe_version <- "1.5.0"
expect_error(run(), "invalid logic report schema|unexpected logic report schema")
stopifnot(!dir.exists(log$dir))
probe_version <- "1.5.2"
expect_error(run(), "Logic validation requires")
stopifnot(!dir.exists(log$dir))
probe_version <- "1.1.1"
valid$version <- "1.1.1"
valid$issues <- list(list(code = "synthetic_test", severity = "error"))
expect_error(run(), "unexpected logic report schema")
stopifnot(!dir.exists(log$dir))
valid$status <- "blocked"
stopifnot(run()$status == "blocked", !dir.exists(log$dir))
valid$issues[[1]]$raw_row <- "should never pass"
expect_error(run(), "unexpected logic report schema")
stopifnot(!dir.exists(log$dir))

# A link to a report outside the private directory must never be accepted.
if (.Platform$OS.type != "windows") {
    scratch <- tempfile("r-report-link-")
    stopifnot(dir.create(scratch, mode = "0700"))
    tryCatch({
        path <- file.path(scratch, "report.json")
        stopifnot(file.symlink(fixture("expected-audit.json"), path))
        expect_error(surveyreplayr:::.read_private_report(path, scratch), "regular private output file")
    }, finally = unlink(scratch, recursive = TRUE))
}
cat("Offline R diagnostics and aggregate overview passed.\n")

python <- Sys.getenv("SURVEYREPLAY_TEST_PYTHON", unset = "")
version <- Sys.getenv("SURVEYREPLAY_TEST_ENGINE_VERSION", unset = "1.1.1")
if (nzchar(python) && version %in% c("1.1.0", "1.1.1", "1.5.0", "1.5.1")) {
    actual <- replay_validate(fixture("before.json"), python = python)
    stopifnot(actual$status == "supported_subset", actual$field_count == 2,
              identical(actual$version, version), identical(actual$full_xpath, FALSE),
              identical(actual$dependencies$working, list("age")))
    a <- replay_audit(fixture("before.json"), fixture("after.json"),
                      fixture("responses.csv"), "working", "yes", weight = "weight",
                      python = python)
    result <- replay_overview(a)
    # Independently evaluate fixture using base R, never in the package API.
    rows <- read.csv(fixture("responses.csv"), stringsAsFactors = FALSE)
    eligible <- rows$age >= 18
    old <- 100 * weighted.mean(rows$working == "yes", rows$weight)
    new <- 100 * weighted.mean(rows$working[eligible] == "yes", rows$weight[eligible])
    stopifnot(close(result$summary$estimate, c(old, new)), close(result$delta, new - old))
    cat("Actual Python logic diagnostics integration passed:", version, "\n")
}
