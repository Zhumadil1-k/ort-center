package com.example.demo.dto;

import jakarta.validation.constraints.*;

import java.math.BigDecimal;

/** Новая оплата по существующей записи на курс (POST /api/payments). */
public record PaymentRequest(
        @NotNull(message = "Укажите запись на курс") Integer enrollmentId,
        @NotNull @DecimalMin(value = "0.01", message = "Сумма должна быть больше 0") BigDecimal amount,
        @NotBlank @Pattern(regexp = "cash|card|transfer|mbank", message = "Способ оплаты: cash, card, transfer, mbank") String method,
        @Pattern(regexp = "paid|pending", message = "Статус: paid или pending") String status,
        Integer receivedBy,
        @Size(max = 200) String note
) {
}
