package com.example.demo.domain;

import java.math.BigDecimal;
import java.math.RoundingMode;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;

/**
 * Курс подготовки к ОРТ. Связи: предмет 1:N курсы, курс 1:N учебные группы.
 */
public class Course extends BaseEntity {

    private Subject subject;
    private String title;
    private CourseLevel level = CourseLevel.BASIC;
    private int durationWeeks;
    private BigDecimal price = BigDecimal.ZERO;
    private boolean active = true;
    private final List<StudyGroup> groups = new ArrayList<>();

    /** Цена с учётом скидки в процентах, округлённая до копеек (тыйынов). */
    public BigDecimal priceWithDiscount(int discountPct) {
        if (discountPct < 0 || discountPct > 50) {
            throw new IllegalArgumentException("Скидка должна быть от 0 до 50%");
        }
        return price.multiply(BigDecimal.valueOf(100 - discountPct))
                .divide(BigDecimal.valueOf(100), 2, RoundingMode.HALF_UP);
    }

    /** Цена за неделю обучения — для сравнения курсов в каталоге. */
    public BigDecimal getPricePerWeek() {
        return durationWeeks == 0 ? price
                : price.divide(BigDecimal.valueOf(durationWeeks), 0, RoundingMode.HALF_UP);
    }

    public List<StudyGroup> getGroups() {
        return Collections.unmodifiableList(groups);
    }

    public void addGroup(StudyGroup group) {
        groups.add(group);
        group.setCourse(this);
    }

    public Subject getSubject() {
        return subject;
    }

    public void setSubject(Subject subject) {
        this.subject = subject;
    }

    public String getTitle() {
        return title;
    }

    public void setTitle(String title) {
        this.title = title;
    }

    public CourseLevel getLevel() {
        return level;
    }

    public void setLevel(CourseLevel level) {
        this.level = level;
    }

    public int getDurationWeeks() {
        return durationWeeks;
    }

    public void setDurationWeeks(int durationWeeks) {
        if (durationWeeks < 1 || durationWeeks > 52) {
            throw new IllegalArgumentException("Длительность курса: 1–52 недели");
        }
        this.durationWeeks = durationWeeks;
    }

    public BigDecimal getPrice() {
        return price;
    }

    public void setPrice(BigDecimal price) {
        if (price == null || price.signum() < 0) {
            throw new IllegalArgumentException("Цена курса не может быть отрицательной");
        }
        this.price = price;
    }

    public boolean isActive() {
        return active;
    }

    public void setActive(boolean active) {
        this.active = active;
    }

    @Override
    public String toString() {
        return "Course{id=" + getId() + ", title='" + title + "', level=" + level + ", price=" + price + "}";
    }
}
