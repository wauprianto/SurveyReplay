# Read only the expected private output file. Refuse links to another file;
# this is defense-in-depth, not a security boundary against trusted code.
.read_private_report <- function(path, dir) {
    if (!isTRUE(utils::file_test("-f", path))) .fail("SurveyReplay produced no report.")
    resolved <- tryCatch(normalizePath(path, winslash = "/", mustWork = TRUE),
                         error = function(e) .fail("SurveyReplay produced no report."))
    expected <- file.path(normalizePath(dir, winslash = "/", mustWork = TRUE),
                          basename(path))
    link <- Sys.readlink(path)
    if (!identical(resolved, expected) || (!is.na(link) && nzchar(link))) {
        .fail("SurveyReplay report must be a regular private output file.")
    }
    size <- file.info(path)$size
    if (!is.finite(size) || size <= 0 || size > .report_limit) {
        .fail("SurveyReplay report is empty or exceeds the R SDK size limit.")
    }
    tryCatch(jsonlite::fromJSON(path, simplifyVector = FALSE),
             error = function(e) .fail("SurveyReplay did not produce valid JSON."))
}

.logic_versions <- c("1.1.0", "1.1.1", "1.5.0", "1.5.1")

.validate_logic_report <- function(x, engine_version) {
    bad <- function() .fail("SurveyReplay returned an unexpected logic report schema.")
    keys <- c("schema", "version", "form_sha256", "status", "field_count",
              "dependencies", "issues", "full_xpath")
    if (!.exact_record(x, keys) || !.finite(x$schema) || x$schema != 1 ||
        !identical(x$version, engine_version) || !.hex(x$form_sha256) ||
        !.text(x$status) || !(x$status %in% c("blocked", "review", "supported_subset")) ||
        !identical(x$full_xpath, FALSE) || !.array(x$issues) ||
        !(is.null(x$field_count) || .count(x$field_count))) bad()
    deps <- x$dependencies
    if (!is.list(deps) || anyDuplicated(names(deps)) ||
        (length(deps) > 0L && (is.null(names(deps)) || any(!nzchar(names(deps))))) ||
        !all(vapply(deps, .text_array, logical(1L)))) bad()
    if (is.null(x$field_count)) {
        if (x$status != "blocked" || length(deps) != 0L) bad()
    } else if (length(deps) != x$field_count) bad()
    for (issue in x$issues) {
        if (!.record(issue, c("code", "severity")) ||
            !all(names(issue) %in% c("code", "severity", "field", "rule", "related_fields")) ||
            !.text(issue$code) || !.text(issue$severity) ||
            !(issue$severity %in% c("error", "unsupported", "review"))) bad()
        for (key in intersect(c("field", "rule"), names(issue))) {
            if (!.text(issue[[key]])) bad()
        }
        if ("related_fields" %in% names(issue) && !.text_array(issue$related_fields)) bad()
    }
    severity <- vapply(x$issues, function(issue) issue$severity, character(1L))
    expected <- if (any(severity %in% c("error", "unsupported"))) "blocked" else
        if (length(severity)) "review" else "supported_subset"
    if (x$status != expected) bad()
    x
}

.logic_invoke <- function(form, python, timeout, runner = .run_process) {
    form <- .local_file(form, "form")
    python <- .python_path(python)
    timeout <- .timeout(timeout)
    dir <- .private_dir()
    on.exit(unlink(dir, recursive = TRUE, force = TRUE), add = TRUE)
    prefix <- c("-I", "-X", "utf8", "-m", "surveyreplay")
    probe <- runner(python, c(prefix, "--version"), dir, timeout, probe = TRUE)
    allowed <- paste("surveyreplay", .logic_versions)
    if (!.finished(probe) || !.text(probe$stdout) ||
        !(trimws(probe$stdout) %in% allowed)) {
        .fail("Logic validation requires trusted SurveyReplay 1.1.0, 1.1.1, 1.5.0 or 1.5.1.")
    }
    version <- .logic_versions[match(trimws(probe$stdout), allowed)]
    output <- file.path(dir, "report.json")
    out <- runner(python, c(prefix, "validate-logic", form, paste0("--output=", output)),
                  dir, timeout)
    if (isTRUE(out$timeout)) .fail("SurveyReplay exceeded the local process timeout.")
    if (!.finished(out)) .fail("SurveyReplay logic validation exited unsuccessfully.")
    .validate_logic_report(.read_private_report(output, dir), version)
}

#' Inspect supported form logic locally without respondent data.
#' @export
replay_validate <- function(form,
                            python = Sys.getenv("SURVEYREPLAY_PYTHON", unset = ""),
                            timeout = 120) {
    .logic_invoke(form, python, timeout)
}

#' Present an existing aggregate replay report in base R without Python.
#' @export
replay_overview <- function(report) {
    if (!.record(report, c("version", "options", "result")) ||
        !.record(report$options, c("target", "positive", "weight", "group", "metric"))) {
        .fail("Supply a schema-1 indicator replay report, not a form diff.")
    }
    options <- report$options
    for (key in c("target", "positive", "weight", "group")) {
        .scalar_text(options[[key]], key, nullable = key != "target")
    }
    options$min_group_size <- .group_size(options$min_group_size, options$group)
    checked <- .validate_report(report, "run", options, report$version)
    sides <- list(checked$result$before, checked$result$after)
    pull <- function(key) vapply(sides, function(x) {
        if (is.null(x[[key]])) NA_real_ else as.numeric(x[[key]])
    }, numeric(1L))
    summary <- data.frame(
        scenario = c("before", "after"),
        eligible = pull("eligible"), valid = pull("valid"),
        missing = pull("missing"), invalid = pull("invalid"),
        unchecked = pull("unchecked"), unknown = pull("unknown"),
        estimate = pull("estimate"), stringsAsFactors = FALSE
    )
    list(version = checked$version, metric = checked$options$metric,
         summary = summary, delta = checked$result$delta,
         comparison_available = !is.null(checked$result$delta),
         warnings_present = length(checked$warnings) > 0L,
         blocked = length(checked$blocked_by) > 0L ||
             "form_id" %in% unlist(checked$warnings))
}
