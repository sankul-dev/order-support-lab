package com.supportlab.orders.web;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.Map;

@RestController
@RequestMapping("/api/auth")
public class AuthController {

    private static final Logger log = LoggerFactory.getLogger("auth");
    private final AuthService auth;

    public AuthController(AuthService auth) { this.auth = auth; }

    public record LoginRequest(String username, String password) {}

    @PostMapping("/login")
    public ResponseEntity<?> login(@RequestBody LoginRequest body) {
        return auth.login(body.username(), body.password() == null ? "" : body.password())
                .<ResponseEntity<?>>map(token -> {
                    log.info("login_success user={}", body.username());
                    return ResponseEntity.ok(Map.of("token", token, "user", body.username()));
                })
                .orElseGet(() -> {
                    log.warn("login_failed user={} reason=bad_credentials", body.username());
                    return ResponseEntity.status(401).body(Map.of(
                            "error", "UNAUTHORIZED", "message", "Wrong username or password"));
                });
    }

    @PostMapping("/logout")
    public Map<String, String> logout(@RequestHeader(value = "Authorization", required = false) String header) {
        if (header != null && header.startsWith("Bearer ")) auth.logout(header.substring(7));
        return Map.of("status", "logged_out");
    }
}
