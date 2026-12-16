package com.example.demo.service;

import com.example.demo.domain.Course;
import com.example.demo.domain.CourseLevel;
import com.example.demo.domain.Subject;
import com.example.demo.dto.CourseDto;
import com.example.demo.dto.CourseRequest;
import com.example.demo.exception.BusinessException;
import com.example.demo.exception.NotFoundException;
import com.example.demo.repository.CourseRepository;
import org.springframework.dao.DataIntegrityViolationException;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.List;

/** Управление курсами в админ-панели (CRUD через CourseRepository). */
@Service
public class CourseService {

    private final CourseRepository courses;

    public CourseService(CourseRepository courses) {
        this.courses = courses;
    }

    public List<CourseDto> findAll() {
        return courses.findAll().stream().map(CourseDto::from).toList();
    }

    public CourseDto get(int id) {
        return CourseDto.from(load(id));
    }

    @Transactional
    public CourseDto create(CourseRequest r) {
        return CourseDto.from(courses.save(apply(new Course(), r)));
    }

    @Transactional
    public CourseDto update(int id, CourseRequest r) {
        return CourseDto.from(courses.save(apply(load(id), r)));
    }

    @Transactional
    public void delete(int id) {
        load(id);
        try {
            courses.deleteById(id);
        } catch (DataIntegrityViolationException e) {
            throw new BusinessException("Курс нельзя удалить: по нему уже есть группы. Сделайте его неактивным");
        }
    }

    private Course load(int id) {
        return courses.findById(id).orElseThrow(() -> new NotFoundException("Курс " + id + " не найден"));
    }

    private static Course apply(Course c, CourseRequest r) {
        c.setSubject(new Subject(r.subjectId(), null, null));
        c.setTitle(r.title().trim());
        c.setLevel(CourseLevel.fromCode(r.level()));
        c.setDurationWeeks(r.durationWeeks());
        c.setPrice(r.price());
        c.setActive(r.active());
        return c;
    }
}
