package com.example.demo.dto;

import jakarta.validation.constraints.*;

import java.math.BigDecimal;

/**
 * Запись ученика в группу с первой оплатой.
 * Выполняется хранимой процедурой sp_enroll_student (одна транзакция).
 */
public record EnrollmentRequest(
        @NotNull(message = "Выберите ученика") Integer studentId,
        @NotNull(message = "Выберите группу") Integer groupId,
        @NotNull @Min(value = 0, message = "Скидка 0–50%") @Max(value = 50, message = "Скидка 0–50%") Integer discountPct,
        @NotNull @DecimalMin(value = "0", message = "Сумма не может быть отрицательной") BigDecimal firstPayment,
        @NotBlank @Pattern(regexp = "cash|card|transfer|mbank", message = "Способ оплаты: cash, card, transfer, mbank") String method,
        Integer operatorId
) {
}
