# Advanced APIs use their own exact version gate. Existing CLI wrappers retain
# their separately verified compatibility policy.
.design_engines <- c("1.1.0", "1.1.1")

.design_numbers <- function(x, label) {
    if (!is.numeric(x) || is.object(x) || !is.null(dim(x)) ||
        !length(x) || length(x) > 100000L || any(!is.finite(x))) {
        .fail(paste0(label, " must be a nonempty finite numeric vector (max 100000)."))
    }
    as.list(unname(x))
}

.design_labels <- function(x, label, n) {
    if (!is.character(x) || is.object(x) || !is.null(dim(x)) ||
        length(x) != n || anyNA(x) || any(!nzchar(trimws(x))) ||
        any(grepl("[[:cntrl:]]", x))) {
        .fail(paste0(label, " must be a character vector of length ", n, "."))
    }
    as.list(unname(x))
}

.design_choice <- function(x, allowed, label) {
    x <- .scalar_text(x, label)
    if (!(x %in% allowed)) .fail(paste0("Unsupported ", label, "."))
    jsonlite::unbox(x)
}

.design_invoke <- function(operation, request, python, timeout,
                           runner = .run_process) {
    force(request)
    python <- .python_path(python)
    timeout <- .timeout(timeout)
    dir <- .private_dir()
    on.exit(unlink(dir, recursive = TRUE, force = TRUE), add = TRUE)
    prefix <- c("-I", "-X", "utf8")
    probe <- runner(python, c(prefix, "-m", "surveyreplay", "--version"),
                    dir, timeout, probe = TRUE)
    allowed <- paste("surveyreplay", .design_engines)
    if (!.finished(probe) || !.text(probe$stdout) ||
        !(trimws(probe$stdout) %in% allowed)) {
        .fail(paste0("Advanced design APIs require trusted SurveyReplay ",
                     paste(.design_engines, collapse = " or "), "."))
    }
    engine_version <- .design_engines[match(trimws(probe$stdout), allowed)]
    script <- system.file("bridge", "design.py", package = "surveyreplayr",
                          mustWork = TRUE)
    input <- file.path(dir, "request.json")
    output <- file.path(dir, "report.json")
    encoded <- tryCatch(jsonlite::toJSON(request, auto_unbox = TRUE,
                         digits = NA, null = "null", na = "null"),
                         error = function(e) .fail("Could not encode design input."))
    if (nchar(encoded, type = "bytes") > .input_limit) {
        .fail("Design request exceeds the R SDK size limit.")
    }
    writeLines(enc2utf8(encoded), input, useBytes = TRUE)
    out <- runner(python, c(prefix, script, operation, input, output), dir, timeout)
    if (isTRUE(out$timeout)) .fail("SurveyReplay exceeded the local process timeout.")
    if (!.finished(out)) .fail("SurveyReplay rejected the design input or exited unsuccessfully.")
    if (!isTRUE(utils::file_test("-f", output))) .fail("SurveyReplay produced no report.")
    size <- file.info(output)$size
    if (!is.finite(size) || size <= 0 || size > .report_limit) {
        .fail("SurveyReplay report is empty or exceeds the R SDK size limit.")
    }
    decoded <- tryCatch(jsonlite::fromJSON(output, simplifyVector = FALSE),
                         error = function(e) .fail("SurveyReplay did not produce valid JSON."))
    if (!.exact_record(decoded, c("schema", "version", "operation", "result")) ||
        !.finite(decoded$schema) || decoded$schema != 1 ||
        !identical(decoded$version, engine_version) ||
        !identical(decoded$operation, operation)) {
        .fail("SurveyReplay returned an unexpected design report envelope.")
    }
    .validate_design_result(decoded$result, operation, request)
    decoded
}

#' Design-aware aggregate estimate from the local Python engine.
#' @export
replay_estimate <- function(values, weights, strata, psu, unit_ids,
                            design, metric = "mean", weight_type = "sampling",
                            python = Sys.getenv("SURVEYREPLAY_PYTHON", unset = ""),
                            timeout = 120) {
    values <- .design_numbers(values, "values")
    n <- length(values)
    weights <- .design_numbers(weights, "weights")
    if (length(weights) != n) .fail("weights and values must have equal length.")
    req <- list(values = values, weights = weights,
                strata = .design_labels(strata, "strata", n),
                psu = .design_labels(psu, "psu", n),
                unit_ids = .design_labels(unit_ids, "unit_ids", n),
                design = .design_choice(design, "with_replacement_ultimate_psu", "design"),
                metric = .design_choice(metric, c("mean", "proportion"), "metric"),
                weight_type = .design_choice(weight_type, "sampling", "weight_type"))
    .design_invoke("estimate", req, python, timeout)
}

#' Post-stratification diagnostics using the local Python engine.
#' @export
replay_poststratify <- function(weights, cells, unit_ids, population_totals,
                               min_cell_size = 2,
                               python = Sys.getenv("SURVEYREPLAY_PYTHON", unset = ""),
                               timeout = 120) {
    weights <- .design_numbers(weights, "weights")
    n <- length(weights)
    if (is.null(names(population_totals)) || anyDuplicated(names(population_totals))) {
        .fail("population_totals must be a uniquely named numeric vector.")
    }
    totals <- .design_numbers(population_totals, "population_totals")
    names(totals) <- unlist(.design_labels(names(population_totals),
                                            "population total names", length(totals)))
    if (!.count(min_cell_size) || min_cell_size < 2) {
        .fail("min_cell_size must be a whole number from 2 to 100000.")
    }
    req <- list(weights = weights, cells = .design_labels(cells, "cells", n),
                unit_ids = .design_labels(unit_ids, "unit_ids", n),
                population_totals = totals, min_cell_size = as.integer(min_cell_size))
    .design_invoke("poststratify", req, python, timeout)
}

.validate_design_result <- function(x, operation, request) {
    bad <- function() .fail("SurveyReplay returned an unexpected or invalid design report schema.")
    if (!.record(x, c("method", "status", "n_units", "warnings")) ||
        !identical(x$status, "experimental") || !.count(x$n_units) ||
        x$n_units != length(request$weights) || !.text_array(x$warnings) ||
        length(x$warnings) == 0L) bad()
    if (operation == "estimate") {
        fields <- c("method", "status", "metric", "scale", "estimate",
                    "variance", "standard_error", "design_df", "n_units",
                    "n_strata", "n_psu", "sum_weights", "confidence_interval",
                    "assumptions", "warnings")
        if (!.exact_record(x, fields) ||
            !identical(x$method, "ratio_taylor_wr_ultimate_psu") ||
            !identical(x$metric, as.character(request$metric)) ||
            !identical(x$scale, if (x$metric == "proportion") "fraction" else "outcome_units") ||
            !all(vapply(x[c("estimate", "variance", "standard_error", "sum_weights")],
                        .finite, logical(1L))) ||
            x$variance < 0 || x$standard_error < 0 || x$sum_weights <= 0 ||
            !all(vapply(x[c("design_df", "n_strata", "n_psu")], .count, logical(1L))) ||
            x$n_strata < 1 || x$n_psu < 2 * x$n_strata ||
            x$n_psu > x$n_units || x$design_df != x$n_psu - x$n_strata ||
            !is.null(x$confidence_interval)) bad()
        if (x$metric == "proportion" && (x$estimate < 0 || x$estimate > 1)) bad()
        assumptions <- list(sampling_weights = "fixed inverse inclusion probabilities",
            strata = "independent", variance = "with_replacement_ultimate_psu",
            finite_population_correction = "none", missing = "reject",
            analysis_units = "unique complete sample units")
        if (!.exact_record(x$assumptions, names(assumptions)) ||
            !identical(x$assumptions[names(assumptions)], assumptions)) bad()
    } else if (operation == "poststratify") {
        fields <- c("method", "status", "weights", "n_units", "n_cells",
                    "min_cell_size_policy", "sum_weights_before", "sum_weights_after",
                    "max_relative_cell_error", "weight_type",
                    "calibration_variance_supported", "warnings")
        if (!.exact_record(x, fields) ||
            !identical(x$method, "poststratification") ||
            !identical(x$weight_type, "calibrated") ||
            !identical(x$calibration_variance_supported, FALSE) ||
            !.count(x$n_cells) || x$n_cells != length(request$population_totals) ||
            !.count(x$min_cell_size_policy) ||
            x$min_cell_size_policy != request$min_cell_size ||
            x$n_units < x$n_cells * x$min_cell_size_policy ||
            !.array(x$weights) || length(x$weights) != x$n_units ||
            !all(vapply(x$weights, function(w) .finite(w) && w > 0, logical(1L))) ||
            !all(vapply(x[c("sum_weights_before", "sum_weights_after",
                           "max_relative_cell_error")], .finite, logical(1L))) ||
            x$sum_weights_before <= 0 || x$sum_weights_after <= 0 ||
            x$max_relative_cell_error < 0 || x$max_relative_cell_error > 1e-12) bad()
    } else bad()
    invisible(TRUE)
}
