package com.example.demo.dto;

import jakarta.validation.constraints.NotBlank;

/** Вход абитуриента по номеру телефона. */
public record LoginRequest(@NotBlank(message = "Введите номер телефона") String phone) {
}
