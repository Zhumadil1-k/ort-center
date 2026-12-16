package com.example.demo.domain;

import java.time.LocalDate;
import java.time.LocalDateTime;
import java.time.Period;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;

/**
 * Абитуриент — клиент сети центров. Таблица students.
 * Связь N:M с учебными группами реализована через класс-связку Enrollment.
 */
public class Student extends Person {

    public static final int MIN_ORT_SCORE = 110;
    public static final int MAX_ORT_SCORE = 245;

    private Integer cityId;
    private String cityName;
    private LocalDate birthDate;
    private Gender gender;
    private String school;
    private int grade;
    private int targetScore = 150;
    private LocalDateTime registeredAt;
    private final List<Enrollment> enrollments = new ArrayList<>();

    public Student() {
    }

    public Student(String fullName, String phone, LocalDate birthDate, Gender gender, String school, int grade) {
        setFullName(fullName);
        setPhone(phone);
        setBirthDate(birthDate);
        setGender(gender);
        setSchool(school);
        setGrade(grade);
    }

    @Override
    public String getRole() {
        return "Абитуриент";
    }

    /** Возраст на сегодня. */
    public int getAge() {
        return birthDate == null ? 0 : Period.between(birthDate, LocalDate.now()).getYears();
    }

    /** Выпускник прошлых лет (grade = 12 в базе). */
    public boolean isGraduate() {
        return grade == 12;
    }

    // ---------- связь 1:N со списком записей ----------

    public List<Enrollment> getEnrollments() {
        return Collections.unmodifiableList(enrollments);
    }

    public void addEnrollment(Enrollment enrollment) {
        if (!enrollments.contains(enrollment)) {
            enrollments.add(enrollment);
        }
    }

    /** Запись в эту группу (в любом статусе), если есть. */
    public java.util.Optional<Enrollment> findEnrollment(StudyGroup group) {
        return enrollments.stream().filter(e -> e.getGroup().equals(group)).findFirst();
    }

    /** Уже записан (активно) в эту группу? */
    public boolean isEnrolledIn(StudyGroup group) {
        return enrollments.stream()
                .anyMatch(e -> e.getGroup().equals(group) && e.getStatus() != EnrollmentStatus.DROPPED);
    }

    // ---------- геттеры / сеттеры с проверками ----------

    public Integer getCityId() {
        return cityId;
    }

    public void setCityId(Integer cityId) {
        this.cityId = cityId;
    }

    public String getCityName() {
        return cityName;
    }

    public void setCityName(String cityName) {
        this.cityName = cityName;
    }

    public LocalDate getBirthDate() {
        return birthDate;
    }

    public void setBirthDate(LocalDate birthDate) {
        if (birthDate != null && birthDate.isAfter(LocalDate.now())) {
            throw new IllegalArgumentException("Дата рождения не может быть в будущем");
        }
        this.birthDate = birthDate;
    }

    public Gender getGender() {
        return gender;
    }

    public void setGender(Gender gender) {
        this.gender = gender;
    }

    public String getSchool() {
        return school;
    }

    public void setSchool(String school) {
        this.school = school == null ? null : school.trim();
    }

    public int getGrade() {
        return grade;
    }

    public void setGrade(int grade) {
        if (grade < 10 || grade > 12) {
            throw new IllegalArgumentException("Класс: 10, 11 или 12 (выпускник)");
        }
        this.grade = grade;
    }

    public int getTargetScore() {
        return targetScore;
    }

    public void setTargetScore(int targetScore) {
        if (targetScore < MIN_ORT_SCORE || targetScore > MAX_ORT_SCORE) {
            throw new IllegalArgumentException("Целевой балл ОРТ: " + MIN_ORT_SCORE + "–" + MAX_ORT_SCORE);
        }
        this.targetScore = targetScore;
    }

    public LocalDateTime getRegisteredAt() {
        return registeredAt;
    }

    public void setRegisteredAt(LocalDateTime registeredAt) {
        this.registeredAt = registeredAt;
    }

    @Override
    public String toString() {
        return "Student{id=" + getId() + ", fullName='" + getFullName() + "', phone='" + getPhone()
                + "', grade=" + grade + ", targetScore=" + targetScore + "}";
    }
}
