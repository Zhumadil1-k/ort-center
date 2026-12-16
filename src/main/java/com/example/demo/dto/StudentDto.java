package com.example.demo.dto;

import com.example.demo.domain.Student;

import java.time.LocalDate;

/** Профиль абитуриента для клиента (DTO: наружу не отдаём саму сущность со связями). */
public record StudentDto(Integer id, String fullName, String shortName, String role, String phone, String email,
                         LocalDate birthDate, int age, String gender, String school, int grade,
                         int targetScore, Integer cityId, String city) {

    public static StudentDto from(Student s) {
        return new StudentDto(s.getId(), s.getFullName(), s.getShortName(), s.getRole(), s.getPhone(), s.getEmail(),
                s.getBirthDate(), s.getAge(), s.getGender().name(), s.getSchool(), s.getGrade(),
                s.getTargetScore(), s.getCityId(), s.getCityName());
    }
}
