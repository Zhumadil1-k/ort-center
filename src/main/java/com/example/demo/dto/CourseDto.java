package com.example.demo.dto;

import com.example.demo.domain.Course;

import java.math.BigDecimal;

public record CourseDto(Integer id, Integer subjectId, String subject, String title, String level, String levelTitle,
                        int durationWeeks, BigDecimal price, boolean active) {

    public static CourseDto from(Course c) {
        return new CourseDto(c.getId(), c.getSubject().getId(), c.getSubject().getName(), c.getTitle(),
                c.getLevel().getCode(), c.getLevel().getTitle(), c.getDurationWeeks(), c.getPrice(), c.isActive());
    }
}
