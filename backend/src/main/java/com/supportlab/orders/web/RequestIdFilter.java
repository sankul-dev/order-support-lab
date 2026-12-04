package com.supportlab.orders.web;

import jakarta.servlet.FilterChain;
import jakarta.servlet.ServletException;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.slf4j.MDC;
import org.springframework.core.Ordered;
import org.springframework.core.annotation.Order;
import org.springframework.stereotype.Component;
import org.springframework.web.filter.OncePerRequestFilter;

import java.io.IOException;
import java.util.UUID;

/**
 * Gives every request a request ID (or reuses the one sent by the browser),
 * puts it in every log line, returns it in the X-Request-Id response header,
 * and writes one summary log line per request.
 *
 * This is what lets support match a user's screenshot / DevTools trace
 * to the exact backend log lines.
 */
@Component
@Order(Ordered.HIGHEST_PRECEDENCE)
public class RequestIdFilter extends OncePerRequestFilter {

    private static final Logger log = LoggerFactory.getLogger("http");
    public static final String HEADER = "X-Request-Id";

    @Override
    protected void doFilterInternal(HttpServletRequest req, HttpServletResponse res, FilterChain chain)
            throws ServletException, IOException {
        String requestId = req.getHeader(HEADER);
        if (requestId == null || requestId.isBlank()) {
            requestId = UUID.randomUUID().toString().substring(0, 8);
        }
        MDC.put("requestId", requestId);
        res.setHeader(HEADER, requestId);
        long start = System.currentTimeMillis();
        try {
            chain.doFilter(req, res);
        } finally {
            long ms = System.currentTimeMillis() - start;
            if (req.getRequestURI().startsWith("/api")) {
                int status = res.getStatus();
                String line = "http_request method={} path={} status={} duration_ms={} user={}";
                Object user = req.getAttribute("user");
                if (status >= 500) log.error(line, req.getMethod(), req.getRequestURI(), status, ms, user);
                else if (status >= 400 || ms > 2000) log.warn(line, req.getMethod(), req.getRequestURI(), status, ms, user);
                else log.info(line, req.getMethod(), req.getRequestURI(), status, ms, user);
            }
            MDC.clear();
        }
    }
}
