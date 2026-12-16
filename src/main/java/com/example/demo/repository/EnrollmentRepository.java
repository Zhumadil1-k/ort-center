package com.example.demo.repository;

import com.example.demo.domain.Enrollment;

import java.util.List;

/** Записи на курсы (таблица enrollments) вместе с их оплатами. */
public interface EnrollmentRepository extends CrudRepository<Enrollment, Integer> {

    List<Enrollment> findByStudentId(int studentId);
}
