package com.supportlab.orders.fault;

import org.springframework.stereotype.Component;

import java.util.EnumMap;
import java.util.Map;

/**
 * On/off switches that break the app on purpose, so you can practise
 * finding the problem from logs, DevTools and Grafana.
 *
 *  SLOW_ORDERS       - the order list takes ~3.5 seconds (performance incident)
 *  PAYMENT_GATEWAY   - paying for an order fails with HTTP 502 (integration incident)
 *  SHORT_SESSION     - login tokens expire after 30 seconds (authentication incident)
 *  DB_ERROR          - order details throw an HTTP 500 (application error)
 */
@Component
public class FaultSwitch {

    public enum Fault { SLOW_ORDERS, PAYMENT_GATEWAY, SHORT_SESSION, DB_ERROR }

    private final Map<Fault, Boolean> state = new EnumMap<>(Fault.class);

    public FaultSwitch() {
        for (Fault f : Fault.values()) {
            // a fault can also be switched on at start-up, e.g. FAULT_SLOW_ORDERS=true
            state.put(f, Boolean.parseBoolean(System.getenv().getOrDefault("FAULT_" + f.name(), "false")));
        }
    }

    public boolean isOn(Fault f) { return state.get(f); }
    public void set(Fault f, boolean on) { state.put(f, on); }
    public Map<Fault, Boolean> all() { return Map.copyOf(state); }
}
