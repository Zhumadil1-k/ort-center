package com.example.demo.repository;

import com.example.demo.domain.MockTestResult;
import com.example.demo.domain.Student;

import java.util.List;
import java.util.Optional;

/** Абитуриенты (таблица students). */
public interface StudentRepository extends CrudRepository<Student, Integer> {

    Optional<Student> findByPhone(String phone);

    /** Результаты пробных тестов ученика (суммы по каждому тесту). */
    List<MockTestResult> findMockResults(int studentId);
}
