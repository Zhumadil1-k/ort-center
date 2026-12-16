package com.example.demo.domain;

/** Статус записи на курс (enrollments.status). */
public enum EnrollmentStatus implements CodedEnum {
    ACTIVE("active", "Учится"),
    COMPLETED("completed", "Окончил"),
    DROPPED("dropped", "Выбыл");

    private final String code;
    private final String title;

    EnrollmentStatus(String code, String title) {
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
    public static EnrollmentStatus fromCode(String code) {
        return CodedEnum.fromCode(EnrollmentStatus.class, code);
    }
}
