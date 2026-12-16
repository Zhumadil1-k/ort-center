package com.example.demo.domain;

import java.time.LocalDate;

/**
 * Результат пробного теста ОРТ (объект-значение, неизменяемый record).
 * equals / hashCode / toString для record генерируются автоматически.
 */
public record MockTestResult(int testId, String title, LocalDate testDate, int score, int maxScore, String details) {

    /** Процент от максимума, 0–100. */
    public double percent() {
        return maxScore == 0 ? 0 : Math.round(1000.0 * score / maxScore) / 10.0;
    }
}
