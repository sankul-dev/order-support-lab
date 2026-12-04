package com.supportlab.orders.web;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.slf4j.MDC;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.RestControllerAdvice;

import java.time.OffsetDateTime;
import java.util.Map;

/**
 * Turns every error into the same JSON shape, always including the requestId,
 * so a user / L1 can quote it and L2 can grep the logs for it.
 */
@RestControllerAdvice
public class GlobalExceptionHandler {

    private static final Logger log = LoggerFactory.getLogger("errors");

    @ExceptionHandler(ApiException.class)
    public ResponseEntity<Map<String, Object>> handleApi(ApiException e) {
        if (e.getStatus().is5xxServerError()) log.error("api_error code={} message=\"{}\"", e.getCode(), e.getMessage());
        else log.warn("api_error code={} message=\"{}\"", e.getCode(), e.getMessage());
        return ResponseEntity.status(e.getStatus()).body(body(e.getCode(), e.getMessage()));
    }

    /** Bad JSON or wrong parameter type -> 400, not 500. */
    @ExceptionHandler({org.springframework.http.converter.HttpMessageNotReadableException.class,
            org.springframework.web.method.annotation.MethodArgumentTypeMismatchException.class,
            org.springframework.web.bind.MissingServletRequestParameterException.class})
    public ResponseEntity<Map<String, Object>> handleBadRequest(Exception e) {
        log.warn("bad_request type={} message=\"{}\"", e.getClass().getSimpleName(), e.getMessage());
        return ResponseEntity.badRequest().body(body("BAD_REQUEST", "Request body or parameters are not valid"));
    }

    @ExceptionHandler(Exception.class)
    public ResponseEntity<Map<String, Object>> handleUnexpected(Exception e) {
        // Spring's own errors (404 no route, 405 wrong method...) keep their real status
        if (e instanceof org.springframework.web.ErrorResponse er) {
            log.warn("request_error status={} message=\"{}\"", er.getStatusCode().value(), e.getMessage());
            return ResponseEntity.status(er.getStatusCode()).body(body("REQUEST_ERROR", e.getMessage()));
        }
        // full stack trace goes to the log, never to the user
        log.error("unhandled_exception type={} message=\"{}\"", e.getClass().getSimpleName(), e.getMessage(), e);
        return ResponseEntity.status(500).body(body("INTERNAL_ERROR",
                "Something went wrong. Please contact support with the request ID."));
    }

    private Map<String, Object> body(String code, String message) {
        return Map.of(
                "error", code,
                "message", message,
                "requestId", String.valueOf(MDC.get("requestId")),
                "timestamp", OffsetDateTime.now().toString());
    }
}
