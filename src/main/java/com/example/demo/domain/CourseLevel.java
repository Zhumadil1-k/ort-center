package com.example.demo.domain;

/** Уровень курса (courses.level). */
public enum CourseLevel implements CodedEnum {
    BASIC("basic", "Базовый"),
    INTENSIVE("intensive", "Интенсив"),
    PREMIUM("premium", "Премиум");

    private final String code;
    private final String title;

    CourseLevel(String code, String title) {
        this.code = code;
        this.title = title;
    }

    @Override
    public String getCode() {
        return code;
    }

    @Override
    public String getTitle() {
        return title;
    }

    /** Значение из базы ("paid") -> константа enum (PAID). */
    public static CourseLevel fromCode(String code) {
        return CodedEnum.fromCode(CourseLevel.class, code);
    }
}
