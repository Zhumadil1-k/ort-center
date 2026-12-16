package com.example.demo.dto;

import com.example.demo.domain.StudyGroup;
import com.example.demo.pricing.DiscountCalculator.Discount;

import java.math.BigDecimal;
import java.time.LocalDate;

/** Группа в каталоге. Скидка и цена считаются для конкретного абитуриента (если он вошёл). */
public record GroupOfferDto(Integer groupId, String code, String branch, String city, String address, String teacher,
                            LocalDate startDate, LocalDate endDate, String statusTitle, int freeSeats, int maxStudents,
                            int discountPct, String discountTitle, BigDecimal priceForYou) {

    public static GroupOfferDto from(StudyGroup g, Discount d) {
        return new GroupOfferDto(g.getId(), g.getCode(), g.getBranch().getName(), g.getBranch().getCity(),
                g.getBranch().getAddress(), g.getTeacher() == null ? null : g.getTeacher().getFullName(),
                g.getStartDate(), g.getEndDate(), g.getStatus().getTitle(), g.getFreeSeats(), g.getMaxStudents(),
                d.pct(), d.title(), g.getCourse().priceWithDiscount(d.pct()));
    }
}
