package com.supportlab.orders.repo;

import com.supportlab.orders.model.Payment;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;

public interface PaymentRepository extends JpaRepository<Payment, Long> {
    List<Payment> findByOrderIdOrderByIdDesc(Long orderId);
}
