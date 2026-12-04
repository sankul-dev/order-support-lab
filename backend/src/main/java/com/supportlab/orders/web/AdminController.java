package com.supportlab.orders.web;

import com.supportlab.orders.fault.FaultSwitch;
import com.supportlab.orders.fault.FaultSwitch.Fault;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.web.bind.annotation.*;

import java.util.Map;

/**
 * LAB ONLY: switch simulated faults on and off.
 *   GET  /api/admin/faults
 *   POST /api/admin/faults/SLOW_ORDERS?on=true
 */
@RestController
@RequestMapping("/api/admin/faults")
public class AdminController {

    private static final Logger log = LoggerFactory.getLogger("admin");
    private final FaultSwitch faults;

    public AdminController(FaultSwitch faults) { this.faults = faults; }

    @GetMapping
    public Map<Fault, Boolean> list() { return faults.all(); }

    @PostMapping("/{fault}")
    public Map<Fault, Boolean> set(@PathVariable Fault fault, @RequestParam boolean on) {
        faults.set(fault, on);
        log.warn("fault_toggled fault={} on={}", fault, on);
        return faults.all();
    }
}
