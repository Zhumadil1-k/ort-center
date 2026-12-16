package com.example.demo.domain;

/** Пол. В базе хранится одной буквой: M / F. */
public enum Gender {
    M("Мужской"),
    F("Женский");

    private final String title;

    Gender(String title) {
        this.title = title;
    }

    public String getTitle() {
        return title;
    }
}
