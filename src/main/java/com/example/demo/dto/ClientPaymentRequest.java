package com.example.demo.dto;

import jakarta.validation.constraints.DecimalMin;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Pattern;

import java.math.BigDecimal;

/** Онлайн-оплата из личного кабинета (попадает в статус «ожидает подтверждения»). */
public record ClientPaymentRequest(
        @NotNull @DecimalMin(value = "1", message = "Минимальная сумма — 1 сом") BigDecimal amount,
        @NotBlank @Pattern(regexp = "card|transfer|mbank", message = "Онлайн можно оплатить картой, переводом или MBank") String method) {
}
