# The Python engine is the single source of statistical truth.
# The R wrapper deliberately accepts only local paths and schema 1 / explicitly
# tested engine versions. Do not normalize the Python executable through a symlink:
# a POSIX virtualenv's bin/python commonly points to the system interpreter.
.engine_versions <- c("0.2.0b1", "0.2.0rc1", "1.0.0", "1.1.0", "1.1.1", "1.5.0", "1.5.1")
.report_limit <- 64 * 1024^2
.input_limit <- 16 * 1024^2

.fail <- function(message) stop(message, call. = FALSE)

.scalar_text <- function(x, label, nullable = FALSE) {
    if (is.null(x) && nullable) return(NULL)
    if (!is.character(x) || is.object(x) || !is.null(dim(x)) ||
        !is.null(names(x)) || length(x) != 1L || is.na(x) ||
        !nzchar(trimws(x)) || grepl("[[:cntrl:]]", x)) {
        .fail(paste0(label, " must be a nonempty character scalar."))
    }
    x
}

.local_file <- function(x, label) {
    x <- .scalar_text(x, label)
    if (grepl("^[[:alpha:]][[:alnum:]+.-]*://", x) ||
        startsWith(x, "//") || startsWith(x, "\\\\")) {
        .fail(paste0(label, " must be a local file, not a URL or UNC share."))
    }
    x <- tryCatch(normalizePath(path.expand(x), winslash = "/", mustWork = TRUE),
                  error = function(e) .fail(paste0(label, " file does not exist.")))
    if (startsWith(x, "//") || startsWith(x, "\\\\")) {
        .fail(paste0(label, " must resolve to a local file, not a UNC share."))
    }
    if (!isTRUE(utils::file_test("-f", x)) || file.access(x, 4L) != 0L) {
        .fail(paste0(label, " must be a readable regular file."))
    }
    size <- file.info(x)$size
    if (!is.finite(size) || size <= 0 || size > .input_limit) {
        .fail(paste0(label, " exceeds the supported file size or is empty."))
    }
    x
}

.python_path <- function(python) {
    python <- .scalar_text(python, "python")
    python <- path.expand(python)
    windows <- .Platform$OS.type == "windows"
    if (windows) {
        if (!grepl("^[A-Za-z]:[/\\\\]", python) ||
            !grepl("[.]exe$", python, ignore.case = TRUE)) {
            .fail("Specify the absolute path to a trusted python.exe (not a command or script).")
        }
    } else if (!startsWith(python, "/") || startsWith(python, "//")) {
        .fail("Specify the absolute path to a trusted Python interpreter.")
    }
    if (!isTRUE(utils::file_test("-f", python)) ||
        file.access(python, 1L) != 0L) {
        .fail("Configured Python interpreter is not an executable file.")
    }
    python
}

.timeout <- function(timeout) {
    if (!is.numeric(timeout) || is.complex(timeout) || is.object(timeout) ||
        !is.null(dim(timeout)) || !is.null(names(timeout)) ||
        length(timeout) != 1L || !is.finite(timeout) ||
        timeout < 1 || timeout > 600) {
        .fail("timeout must be between 1 and 600 seconds.")
    }
    timeout
}

.group_size <- function(min_group_size, group) {
    if (is.null(min_group_size)) return(NULL)
    if (is.null(group) || !is.numeric(min_group_size) || is.complex(min_group_size) ||
        is.object(min_group_size) || !is.null(dim(min_group_size)) ||
        !is.null(names(min_group_size)) ||
        length(min_group_size) != 1L || !is.finite(min_group_size) ||
        min_group_size != floor(min_group_size) ||
        min_group_size < 2 || min_group_size > 100000) {
        .fail("min_group_size requires group and a whole number from 2 to 100000.")
    }
    as.character(as.integer(min_group_size))
}

.private_dir <- function() {
    dir <- tempfile("surveyreplayr-")
    if (!dir.create(dir, mode = "0700", showWarnings = FALSE)) {
        .fail("Cannot create a private temporary report directory.")
    }
    dir
}

.run_process <- function(python, args, wd, timeout, probe = FALSE) {
    # Pass only a small set of operating-system variables, never survey API keys.
    # processx additionally supplies platform-required variables on Windows.
    keep <- c("PATH", "HOME", "USERPROFILE", "SYSTEMROOT", "WINDIR",
              "LANG", "LC_ALL", "LC_CTYPE")
    env <- Sys.getenv(keep, unset = NA_character_)
    env <- env[!is.na(env)]
    env <- c(env, TMPDIR = wd, TEMP = wd, TMP = wd)
    tryCatch(
        processx::run(python, args, wd = wd, timeout = timeout,
                      env = env, stdout = if (probe) "|" else NULL,
                      stderr = NULL, echo = FALSE, echo_cmd = FALSE,
                      error_on_status = FALSE, cleanup_tree = TRUE,
                      windows_verbatim_args = FALSE, windows_hide_window = TRUE,
                      encoding = "UTF-8"),
        error = function(e) .fail("Could not start or manage the local SurveyReplay process.")
    )
}

.finished <- function(out) {
    is.list(out) && identical(out$timeout, FALSE) &&
        is.numeric(out$status) && length(out$status) == 1L &&
        !is.na(out$status) && out$status == 0
}

.record <- function(x, keys) {
    is.list(x) && !is.null(names(x)) && !anyDuplicated(names(x)) &&
        all(keys %in% names(x))
}
.exact_record <- function(x, keys) .record(x, keys) && length(x) == length(keys)
.array <- function(x) is.list(x) && is.null(names(x))
.text <- function(x) is.character(x) && length(x) == 1L && !is.na(x)
.text_array <- function(x) .array(x) && all(vapply(x, .text, logical(1L)))
.finite <- function(x) is.numeric(x) && !is.complex(x) && !is.object(x) &&
    is.null(dim(x)) && is.null(names(x)) && length(x) == 1L && is.finite(x)
.count <- function(x) .finite(x) && x >= 0 && x == floor(x) && x <= 100000
.nd <- function(x) is.null(x) || .finite(x)
.hex <- function(x) .text(x) && grepl("^[a-f0-9]{64}$", x)

.check_summary <- function(x, n, binary) {
    counts <- c("eligible", "outside", "unknown", "valid", "missing",
                "required_missing", "invalid", "unchecked")
    if (binary) counts <- c(counts, "positive")
    keys <- c(counts, "weight_eligible", "weight_valid", "weighted_sum", "estimate")
    if (!.record(x, keys) ||
        !all(names(x) %in% c(keys, if (binary) "bounds")) ||
        !all(vapply(x[counts], .count, logical(1L))) ||
        !all(vapply(x[c("weight_eligible", "weight_valid", "weighted_sum")],
                    .finite, logical(1L))) || !.nd(x$estimate)) return(FALSE)
    if (x$eligible + x$outside + x$unknown != n ||
        x$valid + x$missing + x$invalid + x$unchecked != x$eligible ||
        x$required_missing > x$missing ||
        x$weight_eligible < 0 || x$weight_valid < 0 ||
        x$weight_valid > x$weight_eligible ||
        (x$valid == 0L) != is.null(x$estimate)) return(FALSE)
    if (binary) {
        if (x$positive > x$valid || x$weighted_sum < 0 ||
            (!is.null(x$estimate) && (x$estimate < 0 || x$estimate > 100))) {
            return(FALSE)
        }
        if ((x$weight_eligible > 0) != ("bounds" %in% names(x))) return(FALSE)
        if ("bounds" %in% names(x)) {
            if (!.array(x$bounds) || length(x$bounds) != 2L ||
                !all(vapply(x$bounds, .finite, logical(1L))) ||
                x$bounds[[1L]] < 0 || x$bounds[[2L]] > 100 ||
                x$bounds[[1L]] > x$bounds[[2L]]) return(FALSE)
        }
    }
    TRUE
}

.check_paired <- function(x, binary) {
    keys <- c("n", "before", "after", "delta", "flow")
    if ("label" %in% names(x)) keys <- c(keys, "label")
    if (!.exact_record(x, keys) ||
        !.count(x$n) || !.nd(x$delta)) return(FALSE)
    keys <- c("kept", "entered", "left", "outside", "unknown")
    if (!.exact_record(x$flow, keys) ||
        !all(vapply(x$flow[keys], .count, logical(1L))) ||
        sum(unlist(x$flow[keys], use.names = FALSE)) != x$n) return(FALSE)
    .check_summary(x$before, x$n, binary) &&
        .check_summary(x$after, x$n, binary)
}

.validate_report <- function(x, operation, options, engine_version) {
    if (!.text(engine_version) || !(engine_version %in% .engine_versions)) {
        .fail("Unsupported SurveyReplay engine version.")
    }
    bad <- function() .fail("SurveyReplay returned an unexpected or invalid report schema.")
    fields <- c("schema", "version", "forms", "changes", "warnings",
                "blocked_by", "groups", "result", "sha256")
    if (operation == "run") fields <- c(fields, "options", "numeric_policy", "unavailable")
    if (!.exact_record(x, fields) || !.finite(x$schema) || x$schema != 1 ||
        !.text(x$version) || x$version != engine_version ||
        !.array(x$forms) || length(x$forms) != 2L ||
        !.array(x$changes) || !.text_array(x$warnings) ||
        !.text_array(x$blocked_by) || !.array(x$groups) ||
        !.record(x$sha256, c("before", "after"))) bad()
    for (f in x$forms) {
        if (!.exact_record(f, c("id", "version", "fields")) ||
            !.text(f$id) || !.text(f$version) || !.count(f$fields)) bad()
    }
    for (change in x$changes) {
        if (!.exact_record(change, c("field", "change", "risk", "before", "after")) ||
            !.text(change$field) || !.text(change$change) || !.text(change$risk)) bad()
    }
    hashes <- if (operation == "run") c("before", "after", "data") else c("before", "after")
    if (!.record(x$sha256, hashes) || length(x$sha256) != length(hashes) ||
        !all(vapply(x$sha256[hashes], .hex, logical(1L)))) bad()
    if (operation == "diff") {
        if (!is.null(x$result) || length(x$groups) != 0L) bad()
        return(x)
    }
    keys <- c("target", "positive", "weight", "group", "metric")
    if (!is.null(options$min_group_size)) keys <- c(keys, "min_group_size")
    if (!.exact_record(x$options, keys) ||
        !.text(x$numeric_policy) ||
        x$numeric_policy != "bounded_exact_rational_then_json_number" ||
        !.text_array(x$unavailable)) bad()
    for (key in c("target", "weight", "group")) {
        if (!identical(x$options[[key]], options[[key]])) bad()
    }
    # The engine strips the positive code; R does not recalculate any outcomes.
    if (!identical(x$options$positive, options$positive) ||
        !identical(x$options$metric, if (is.null(options$positive)) "mean" else "proportion")) bad()
    if (!is.null(options$min_group_size)) {
        if (!.count(x$options$min_group_size) ||
            x$options$min_group_size != as.integer(options$min_group_size)) bad()
    } else if (!is.null(x$options$min_group_size)) bad()
    binary <- identical(x$options$metric, "proportion")
    if (!.check_paired(x$result, binary) || "label" %in% names(x$result) ||
        length(x$groups) > 50L) bad()
    if ((length(x$blocked_by) > 0L || "form_id" %in% unlist(x$warnings)) &&
        !is.null(x$result$delta)) bad()
    if ((is.null(x$result$before$estimate) || is.null(x$result$after$estimate)) &&
        !is.null(x$result$delta)) bad()
    if (is.null(options$group) && length(x$groups) != 0L) bad()
    if ("small_groups" %in% unlist(x$warnings) && length(x$groups) != 0L) bad()
    if (length(x$groups) != 0L) {
        for (g in x$groups) {
            if (!.record(g, "label") ||
                !(is.null(g$label) || .text(g$label)) ||
                !.check_paired(g, binary)) bad()
        }
        group_n <- sum(vapply(x$groups, function(g) as.numeric(g$n), numeric(1L)))
        if (group_n != x$result$n) bad()
    }
    x
}

.invoke <- function(operation, before, after, data = NULL, options = list(),
                    python, timeout, runner = .run_process) {
    # Force input validation before even probing the configured executable.
    force(before)
    force(after)
    force(data)
    force(options)
    python <- .python_path(python)
    timeout <- .timeout(timeout)
    dir <- .private_dir()
    on.exit(unlink(dir, recursive = TRUE, force = TRUE), add = TRUE)
    # Isolated mode prevents current directory / PYTHONPATH imports.
    prefix <- c("-I", "-X", "utf8", "-m", "surveyreplay")
    probe <- runner(python, c(prefix, "--version"), dir, timeout, probe = TRUE)
    allowed <- paste("surveyreplay", .engine_versions)
    if (!.finished(probe) || !.text(probe$stdout) ||
        !(trimws(probe$stdout) %in% allowed)) {
        .fail(paste0("Configure a trusted Python environment with SurveyReplay ",
                     paste(.engine_versions, collapse = " or "),
                     " installed. Other engine versions are not yet supported."))
    }
    engine_version <- .engine_versions[match(trimws(probe$stdout), allowed)]
    report <- file.path(dir, "report.json")
    args <- c(prefix, operation, before, after)
    if (operation == "run") {
        args <- c(args, data, paste0("--target=", options$target))
        for (key in c("positive", "weight", "group", "min_group_size")) {
            value <- options[[key]]
            if (!is.null(value)) {
                args <- c(args, paste0("--", chartr("_", "-", key), "=", value))
            }
        }
    }
    args <- c(args, "--format=json", paste0("--output=", report))
    out <- runner(python, args, dir, timeout)
    if (isTRUE(out$timeout)) .fail("SurveyReplay exceeded the local process timeout.")
    if (!.finished(out)) .fail("SurveyReplay rejected the input or exited unsuccessfully; no report was returned.")
    decoded <- .read_private_report(report, dir)
    .validate_report(decoded, operation, options, engine_version)
}

#' Compare two local form snapshots.
#' @export
replay_diff <- function(before, after,
                        python = Sys.getenv("SURVEYREPLAY_PYTHON", unset = ""),
                        timeout = 120) {
    .invoke("diff", .local_file(before, "before"), .local_file(after, "after"),
            python = python, timeout = timeout)
}

#' Replay an indicator over the same historical responses.
#' @export
replay_audit <- function(before, after, data, target, positive = NULL,
                         weight = NULL, group = NULL, min_group_size = NULL,
                         python = Sys.getenv("SURVEYREPLAY_PYTHON", unset = ""),
                         timeout = 120) {
    target <- .scalar_text(target, "target")
    positive <- .scalar_text(positive, "positive", nullable = TRUE)
    # Refuse surrounding whitespace rather than silently rewriting an exact code.
    if (!is.null(positive) &&
        !identical(positive, trimws(positive, whitespace = "[\\h\\v]"))) {
        .fail("positive must not have leading or trailing whitespace.")
    }
    weight <- .scalar_text(weight, "weight", nullable = TRUE)
    group <- .scalar_text(group, "group", nullable = TRUE)
    options <- list(target = target, positive = positive, weight = weight,
                    group = group, min_group_size = .group_size(min_group_size, group))
    .invoke("run", .local_file(before, "before"), .local_file(after, "after"),
            data = .local_file(data, "data"), options = options,
            python = python, timeout = timeout)
}
