package com.example.demo.repository;

import com.example.demo.domain.Payment;

import java.util.List;

/** Оплаты (таблица payments). */
public interface PaymentRepository extends CrudRepository<Payment, Integer> {

    List<Payment> findByEnrollmentId(int enrollmentId);
}
