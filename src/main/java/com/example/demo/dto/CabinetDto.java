package com.example.demo.dto;

import com.example.demo.domain.MockTestResult;

import java.math.BigDecimal;
import java.util.List;

/** Личный кабинет абитуриента. */
public record CabinetDto(StudentDto student, List<EnrollmentDto> enrollments,
                         List<MockTestResult> mockTests, BigDecimal totalDebt, Integer bestMockScore) {
}
