package com.example.demo.dto;

import com.example.demo.domain.Gender;
import com.example.demo.domain.Student;
import jakarta.validation.constraints.*;

import java.time.LocalDate;

/**
 * Данные абитуриента для регистрации / изменения (клиент и админ-панель).
 * Аннотации повторяют ограничения таблицы students, чтобы ошибка была видна до запроса к БД.
 */
public record StudentRequest(
        Integer cityId,
        @NotBlank(message = "ФИО обязательно") @Size(max = 100) String fullName,
        @NotNull(message = "Дата рождения обязательна") @Past LocalDate birthDate,
        @NotBlank @Pattern(regexp = "[MF]", message = "Пол: M или F") String gender,
        @NotBlank(message = "Телефон обязателен") @Size(max = 20) String phone,
        @Email(message = "Некорректный e-mail") @Size(max = 100) String email,
        @NotBlank(message = "Школа обязательна") @Size(max = 120) String school,
        @NotNull @Min(value = 10, message = "Класс: 10, 11 или 12") @Max(12) Integer grade,
        @Min(value = 110, message = "Целевой балл ОРТ: 110–245") @Max(245) Integer targetScore
) {

    /** Переносит данные запроса в сущность (новую или загруженную из БД). */
    public Student applyTo(Student s) {
        s.setCityId(cityId);
        s.setFullName(fullName);
        s.setBirthDate(birthDate);
        s.setGender(Gender.valueOf(gender));
        s.setPhone(phone);
        s.setEmail(email);
        s.setSchool(school);
        s.setGrade(grade);
        if (targetScore != null) {
            s.setTargetScore(targetScore);
        }
        return s;
    }
}
