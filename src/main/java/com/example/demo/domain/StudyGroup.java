package com.example.demo.domain;

import java.time.LocalDate;
import java.time.temporal.ChronoUnit;

/**
 * Учебная группа: курс + филиал + преподаватель + расписание.
 * Абитуриенты связаны с группами отношением N:M через Enrollment.
 */
public class StudyGroup extends BaseEntity {

    private String code;
    private Course course;
    private Branch branch;
    private Teacher teacher;
    private LocalDate startDate;
    private LocalDate endDate;
    private int maxStudents = 15;
    private int enrolledCount;
    private GroupStatus status = GroupStatus.PLANNED;

    /** Запись открыта только в группы «Набор» и «Идут занятия». */
    public boolean isOpenForEnrollment() {
        return status == GroupStatus.PLANNED || status == GroupStatus.ACTIVE;
    }

    public int getFreeSeats() {
        return Math.max(maxStudents - enrolledCount, 0);
    }

    public boolean hasFreeSeats() {
        return getFreeSeats() > 0;
    }

    /** Сколько дней до старта (отрицательное число — группа уже идёт). */
    public long daysUntilStart() {
        return ChronoUnit.DAYS.between(LocalDate.now(), startDate);
    }

    public String getCode() {
        return code;
    }

    public void setCode(String code) {
        this.code = code;
    }

    public Course getCourse() {
        return course;
    }

    public void setCourse(Course course) {
        this.course = course;
    }

    public Branch getBranch() {
        return branch;
    }

    public void setBranch(Branch branch) {
        this.branch = branch;
    }

    public Teacher getTeacher() {
        return teacher;
    }

    public void setTeacher(Teacher teacher) {
        this.teacher = teacher;
    }

    public LocalDate getStartDate() {
        return startDate;
    }

    public void setStartDate(LocalDate startDate) {
        this.startDate = startDate;
    }

    public LocalDate getEndDate() {
        return endDate;
    }

    public void setEndDate(LocalDate endDate) {
        if (startDate != null && endDate != null && !endDate.isAfter(startDate)) {
            throw new IllegalArgumentException("Дата окончания должна быть позже даты начала");
        }
        this.endDate = endDate;
    }

    public int getMaxStudents() {
        return maxStudents;
    }

    public void setMaxStudents(int maxStudents) {
        if (maxStudents < 1 || maxStudents > 40) {
            throw new IllegalArgumentException("В группе может быть от 1 до 40 учеников");
        }
        this.maxStudents = maxStudents;
    }

    public int getEnrolledCount() {
        return enrolledCount;
    }

    public void setEnrolledCount(int enrolledCount) {
        this.enrolledCount = enrolledCount;
    }

    public GroupStatus getStatus() {
        return status;
    }

    public void setStatus(GroupStatus status) {
        this.status = status;
    }

    @Override
    public String toString() {
        return "StudyGroup{id=" + getId() + ", code='" + code + "', status=" + status
                + ", seats=" + enrolledCount + "/" + maxStudents + "}";
    }
}
