package com.example.demo.dto;

import com.example.demo.domain.Payment;

import java.math.BigDecimal;
import java.time.LocalDateTime;

public record PaymentDto(Integer id, BigDecimal amount, String method, String methodTitle,
                         String status, String statusTitle, LocalDateTime paidAt, String note) {

    public static PaymentDto from(Payment p) {
        return new PaymentDto(p.getId(), p.getAmount(), p.getMethod().getCode(), p.getMethod().getTitle(),
                p.getStatus().getCode(), p.getStatus().getTitle(), p.getPaidAt(), p.getNote());
    }
}
