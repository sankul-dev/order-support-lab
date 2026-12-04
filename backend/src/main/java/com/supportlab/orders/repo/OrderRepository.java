package com.supportlab.orders.repo;

import com.supportlab.orders.model.Order;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;

public interface OrderRepository extends JpaRepository<Order, Long> {
    List<Order> findAllByOrderByIdDesc();
    List<Order> findByStatusOrderByIdDesc(String status);
}
