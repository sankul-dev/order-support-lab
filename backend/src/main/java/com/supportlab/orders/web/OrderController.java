package com.supportlab.orders.web;

import com.supportlab.orders.fault.FaultSwitch;
import com.supportlab.orders.fault.FaultSwitch.Fault;
import com.supportlab.orders.model.Order;
import com.supportlab.orders.model.Payment;
import com.supportlab.orders.repo.OrderRepository;
import com.supportlab.orders.repo.PaymentRepository;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.dao.DataAccessResourceFailureException;
import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.*;

import java.math.BigDecimal;
import java.util.List;

@RestController
@RequestMapping("/api/orders")
public class OrderController {

    private static final Logger log = LoggerFactory.getLogger("orders");
    private final OrderRepository repo;
    private final PaymentRepository payments;
    private final FaultSwitch faults;

    public OrderController(OrderRepository repo, PaymentRepository payments, FaultSwitch faults) {
        this.repo = repo;
        this.payments = payments;
        this.faults = faults;
    }

    public record CreateOrder(String customerName, String product, Integer quantity, BigDecimal amount) {}

    @GetMapping
    public List<Order> list(@RequestParam(required = false) String status) throws InterruptedException {
        if (faults.isOn(Fault.SLOW_ORDERS)) {
            log.warn("slow_query table=orders note=full_scan_missing_index");
            Thread.sleep(3500);
        }
        return status == null ? repo.findAllByOrderByIdDesc() : repo.findByStatusOrderByIdDesc(status);
    }

    @GetMapping("/{id}")
    public Order get(@PathVariable Long id) {
        if (faults.isOn(Fault.DB_ERROR)) {
            throw new DataAccessResourceFailureException(
                    "Could not get JDBC connection: connection pool exhausted (HikariPool-1, active=10, waiting=25)");
        }
        return repo.findById(id).orElseThrow(() -> new ApiException(HttpStatus.NOT_FOUND,
                "ORDER_NOT_FOUND", "Order " + id + " does not exist"));
    }

    @GetMapping("/{id}/payments")
    public List<Payment> paymentsFor(@PathVariable Long id) {
        return payments.findByOrderIdOrderByIdDesc(id);
    }

    @PostMapping
    @ResponseStatus(HttpStatus.CREATED)
    public Order create(@RequestBody CreateOrder body) {
        if (body.customerName() == null || body.customerName().isBlank()
                || body.product() == null || body.product().isBlank()
                || body.quantity() == null || body.quantity() < 1
                || body.amount() == null || body.amount().signum() <= 0) {
            throw new ApiException(HttpStatus.BAD_REQUEST, "VALIDATION_FAILED",
                    "customerName, product, quantity (>=1) and amount (>0) are required");
        }
        Order o = new Order();
        o.setCustomerName(body.customerName().trim());
        o.setProduct(body.product().trim());
        o.setQuantity(body.quantity());
        o.setAmount(body.amount());
        Order saved = repo.save(o);
        log.info("order_created id={} amount={} product=\"{}\"", saved.getId(), saved.getAmount(), saved.getProduct());
        return saved;
    }

    @PostMapping("/{id}/pay")
    public Order pay(@PathVariable Long id) {
        Order o = repo.findById(id).orElseThrow(() -> new ApiException(HttpStatus.NOT_FOUND,
                "ORDER_NOT_FOUND", "Order " + id + " does not exist"));
        if (!"PENDING".equals(o.getStatus()) && !"PAYMENT_FAILED".equals(o.getStatus())) {
            throw new ApiException(HttpStatus.CONFLICT, "INVALID_STATE",
                    "Order " + id + " is " + o.getStatus() + " and cannot be paid");
        }
        if (faults.isOn(Fault.PAYMENT_GATEWAY)) {
            o.setStatus("PAYMENT_FAILED");
            repo.save(o);
            payments.save(new Payment(id, "FAILED", o.getAmount(), "GATEWAY_TIMEOUT"));
            log.error("payment_failed order_id={} provider=MockPay error=gateway_timeout timeout_ms=5000", id);
            throw new ApiException(HttpStatus.BAD_GATEWAY, "PAYMENT_GATEWAY_ERROR",
                    "Payment provider did not respond. Order kept as PAYMENT_FAILED, it is safe to retry.");
        }
        o.setStatus("PAID");
        payments.save(new Payment(id, "SUCCESS", o.getAmount(), null));
        log.info("payment_success order_id={} amount={}", id, o.getAmount());
        return repo.save(o);
    }

    @PatchMapping("/{id}/status")
    public Order updateStatus(@PathVariable Long id, @RequestParam String value) {
        List<String> allowed = List.of("PENDING", "PAID", "SHIPPED", "DELIVERED", "CANCELLED", "PAYMENT_FAILED");
        if (!allowed.contains(value)) {
            throw new ApiException(HttpStatus.BAD_REQUEST, "INVALID_STATUS", "Allowed: " + allowed);
        }
        Order o = repo.findById(id).orElseThrow(() -> new ApiException(HttpStatus.NOT_FOUND,
                "ORDER_NOT_FOUND", "Order " + id + " does not exist"));
        String old = o.getStatus();
        o.setStatus(value);
        log.info("order_status_changed id={} from={} to={}", id, old, value);
        return repo.save(o);
    }
}
