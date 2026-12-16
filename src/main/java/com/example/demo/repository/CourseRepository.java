package com.example.demo.repository;

import com.example.demo.domain.Course;

import java.util.List;

/** Курсы (таблица courses + предмет). */
public interface CourseRepository extends CrudRepository<Course, Integer> {

    /** Курсы, которые показываются в каталоге для клиентов. */
    List<Course> findAllActive();
}
