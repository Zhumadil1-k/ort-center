package com.example.demo.domain;

/** Преподаватель (сотрудник с должностью teacher, таблица employees). */
public class Teacher extends Person {

    public Teacher() {
    }

    public Teacher(Integer id, String fullName) {
        setId(id);
        setFullName(fullName);
    }

    @Override
    public String getRole() {
        return "Преподаватель";
    }

    @Override
    public String toString() {
        return "Teacher{id=" + getId() + ", fullName='" + getFullName() + "'}";
    }
}
