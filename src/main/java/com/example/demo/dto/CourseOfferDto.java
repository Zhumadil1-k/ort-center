package com.example.demo.dto;

import com.example.demo.domain.Course;

import java.math.BigDecimal;
import java.util.List;

/** Карточка курса в каталоге: курс и открытые для записи группы. */
public record CourseOfferDto(Integer courseId, String title, String subject, String subjectCode, boolean mainTest,
                             String level, String levelTitle, int durationWeeks, BigDecimal price,
                             BigDecimal pricePerWeek, List<GroupOfferDto> groups) {

    public static CourseOfferDto from(Course c, List<GroupOfferDto> groups) {
        return new CourseOfferDto(c.getId(), c.getTitle(), c.getSubject().getName(), c.getSubject().getCode(),
                c.getSubject().isMainTest(), c.getLevel().getCode(), c.getLevel().getTitle(), c.getDurationWeeks(),
                c.getPrice(), c.getPricePerWeek(), groups);
    }
}
