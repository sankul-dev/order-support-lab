package com.supportlab.orders.model;

import jakarta.persistence.*;
import java.math.BigDecimal;
import java.time.OffsetDateTime;

/** One payment attempt for an order (SUCCESS or FAILED). */
@Entity
@Table(name = "payments")
public class Payment {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(name = "order_id", nullable = false)
    private Long orderId;

    @Column(nullable = false)
    private String provider;

    @Column(nullable = false)
    private String status;

    @Column(nullable = false)
    private BigDecimal amount;

    @Column(name = "error_code")
    private String errorCode;

    @Column(name = "created_at", nullable = false)
    private OffsetDateTime createdAt;

    protected Payment() {}

    public Payment(Long orderId, String status, BigDecimal amount, String errorCode) {
        this.orderId = orderId;
        this.provider = "MockPay";
        this.status = status;
        this.amount = amount;
        this.errorCode = errorCode;
    }

    @PrePersist
    void onCreate() { createdAt = OffsetDateTime.now(); }

    public Long getId() { return id; }
    public Long getOrderId() { return orderId; }
    public String getProvider() { return provider; }
    public String getStatus() { return status; }
    public BigDecimal getAmount() { return amount; }
    public String getErrorCode() { return errorCode; }
    public OffsetDateTime getCreatedAt() { return createdAt; }
}
