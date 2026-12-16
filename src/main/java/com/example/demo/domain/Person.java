package com.example.demo.domain;

/**
 * Абстрактный человек: общее для абитуриента и преподавателя (наследование).
 * Метод getRole() — абстрактный, каждый наследник отвечает по-своему (полиморфизм).
 */
public abstract class Person extends BaseEntity {

    private String fullName;
    private String phone;
    private String email;

    public abstract String getRole();

    public String getFullName() {
        return fullName;
    }

    public void setFullName(String fullName) {
        if (fullName == null || fullName.isBlank()) {
            throw new IllegalArgumentException("ФИО не может быть пустым");
        }
        this.fullName = fullName.trim();
    }

    public String getPhone() {
        return phone;
    }

    public void setPhone(String phone) {
        this.phone = phone == null ? null : phone.trim();
    }

    public String getEmail() {
        return email;
    }

    public void setEmail(String email) {
        this.email = email == null || email.isBlank() ? null : email.trim();
    }

    /** Короткое имя: «Асанов Б.» */
    public String getShortName() {
        if (fullName == null) {
            return "";
        }
        String[] parts = fullName.split("\\s+");
        return parts.length > 1 ? parts[0] + " " + parts[1].charAt(0) + "." : fullName;
    }
}
