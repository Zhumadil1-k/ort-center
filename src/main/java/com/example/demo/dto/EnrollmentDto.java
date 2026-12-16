package com.example.demo.dto;

import com.example.demo.domain.Enrollment;
import com.example.demo.domain.StudyGroup;

import java.math.BigDecimal;
import java.time.LocalDate;
import java.util.List;

/** Запись на курс в личном кабинете: группа, деньги и история оплат. */
public record EnrollmentDto(Integer id, Integer groupId, String groupCode, String course, String subject,
                            String branch, String teacher, LocalDate startDate, LocalDate endDate,
                            String groupStatusTitle, String status, String statusTitle,
                            int discountPct, BigDecimal finalPrice, BigDecimal paid, BigDecimal pending,
                            BigDecimal debt, boolean fullyPaid, List<PaymentDto> payments) {

    public static EnrollmentDto from(Enrollment e) {
        StudyGroup g = e.getGroup();
        return new EnrollmentDto(e.getId(), g.getId(), g.getCode(), g.getCourse().getTitle(),
                g.getCourse().getSubject().getName(), g.getBranch().getName(),
                g.getTeacher() == null ? null : g.getTeacher().getFullName(),
                g.getStartDate(), g.getEndDate(), g.getStatus().getTitle(),
                e.getStatus().getCode(), e.getStatus().getTitle(), e.getDiscountPct(), e.getFinalPrice(),
                e.getPaidAmount(), e.getPendingAmount(), e.getDebt(), e.isFullyPaid(),
                e.getPayments().stream().map(PaymentDto::from).toList());
    }
}
