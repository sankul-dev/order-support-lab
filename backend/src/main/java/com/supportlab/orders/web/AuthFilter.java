package com.supportlab.orders.web;

import jakarta.servlet.FilterChain;
import jakarta.servlet.ServletException;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.slf4j.MDC;
import org.springframework.core.annotation.Order;
import org.springframework.stereotype.Component;
import org.springframework.web.filter.OncePerRequestFilter;

import java.io.IOException;
import java.time.Instant;

/** Checks "Authorization: Bearer <token>" on every /api/orders call. */
@Component
@Order(10)
public class AuthFilter extends OncePerRequestFilter {

    private static final Logger log = LoggerFactory.getLogger("auth");
    private final AuthService auth;

    public AuthFilter(AuthService auth) { this.auth = auth; }

    @Override
    protected boolean shouldNotFilter(HttpServletRequest req) {
        return !req.getRequestURI().startsWith("/api/orders");
    }

    @Override
    protected void doFilterInternal(HttpServletRequest req, HttpServletResponse res, FilterChain chain)
            throws ServletException, IOException {
        String header = req.getHeader("Authorization");
        if (header == null || !header.startsWith("Bearer ")) {
            reject(res, "missing_token", "Login required");
            return;
        }
        var session = auth.find(header.substring(7));
        if (session.isEmpty()) {
            reject(res, "unknown_token", "Invalid session, please log in again");
            return;
        }
        if (session.get().expiresAt().isBefore(Instant.now())) {
            log.warn("auth_failed reason=token_expired user={} expired_at={}",
                    session.get().user(), session.get().expiresAt());
            reject(res, "token_expired", "Session expired, please log in again");
            return;
        }
        req.setAttribute("user", session.get().user());
        chain.doFilter(req, res);
    }

    private void reject(HttpServletResponse res, String reason, String message) throws IOException {
        if (!"token_expired".equals(reason)) log.warn("auth_failed reason={}", reason);
        res.setStatus(401);
        res.setContentType("application/json");
        res.getWriter().write(String.format(
                "{\"error\":\"UNAUTHORIZED\",\"reason\":\"%s\",\"message\":\"%s\",\"requestId\":\"%s\"}",
                reason, message, MDC.get("requestId")));
    }
}
