package com.example.demo.domain;

/** Статус учебной группы (study_groups.status). */
public enum GroupStatus implements CodedEnum {
    PLANNED("planned", "Набор"),
    ACTIVE("active", "Идут занятия"),
    FINISHED("finished", "Завершена"),
    CANCELLED("cancelled", "Отменена");

    private final String code;
    private final String title;

    GroupStatus(String code, String title) {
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
    public static GroupStatus fromCode(String code) {
        return CodedEnum.fromCode(GroupStatus.class, code);
    }
}
