package com.example.demo.repository;

import com.example.demo.domain.StudyGroup;

import java.util.List;
import java.util.Optional;

/** Учебные группы. Только чтение: группами управляет админ-панель через GroupService. */
public interface StudyGroupRepository {

    Optional<StudyGroup> findById(int id);

    /** Группы в статусе «Набор» / «Идут занятия» (с курсом, филиалом, преподавателем и числом учеников). */
    List<StudyGroup> findOpen();
}
