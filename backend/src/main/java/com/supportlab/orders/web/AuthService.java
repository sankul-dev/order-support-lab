package com.supportlab.orders.web;

import com.supportlab.orders.fault.FaultSwitch;
import org.springframework.stereotype.Service;

import java.time.Instant;
import java.util.Map;
import java.util.Optional;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;

/**
 * Very small token login, for the lab only (demo users, in-memory sessions).
 * Normal session = 30 minutes. With the SHORT_SESSION fault = 30 seconds.
 */
@Service
public class AuthService {

    public record Session(String user, Instant expiresAt) {}

    private static final Map<String, String> DEMO_USERS = Map.of(
            "support", "support123",
            "priya", "priya123");

    private final Map<String, Session> sessions = new ConcurrentHashMap<>();
    private final FaultSwitch faults;

    public AuthService(FaultSwitch faults) { this.faults = faults; }

    public Optional<String> login(String user, String password) {
        if (user == null || !password.equals(DEMO_USERS.get(user))) return Optional.empty();
        long ttl = faults.isOn(FaultSwitch.Fault.SHORT_SESSION) ? 30 : 30 * 60;
        String token = UUID.randomUUID().toString();
        sessions.put(token, new Session(user, Instant.now().plusSeconds(ttl)));
        return Optional.of(token);
    }

    /** Returns the session, or empty if the token is unknown. Expiry is checked by the caller. */
    public Optional<Session> find(String token) {
        return Optional.ofNullable(sessions.get(token));
    }

    public void logout(String token) { sessions.remove(token); }
}
