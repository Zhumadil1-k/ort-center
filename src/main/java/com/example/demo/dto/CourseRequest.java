package com.example.demo.dto;

import jakarta.validation.constraints.*;

import java.math.BigDecimal;

/** Создание / изменение курса в админ-панели. */
public record CourseRequest(
        @NotNull(message = "Выберите предмет") Integer subjectId,
        @NotBlank(message = "Название обязательно") @Size(max = 120) String title,
        @NotBlank @Pattern(regexp = "basic|intensive|premium", message = "Уровень: basic, intensive, premium") String level,
        @NotNull @Min(value = 1, message = "Длительность 1–52 недели") @Max(value = 52, message = "Длительность 1–52 недели") Integer durationWeeks,
        @NotNull @DecimalMin(value = "0", message = "Цена не может быть отрицательной") BigDecimal price,
        boolean active) {
}
