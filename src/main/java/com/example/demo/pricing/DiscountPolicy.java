package com.example.demo.pricing;

import com.example.demo.domain.Student;
import com.example.demo.domain.StudyGroup;

/**
 * Стратегия скидки при записи на курс (паттерн Strategy).
 * Каждая реализация — отдельный Spring-бин; DiscountCalculator получает их все
 * через конструктор (List<DiscountPolicy>) и выбирает максимальную скидку.
 * Чтобы добавить новую акцию, достаточно написать ещё один @Component — сервисы менять не нужно.
 */
public interface DiscountPolicy {

    /** Размер скидки в процентах (0, если акция не подходит). */
    int discountPct(Student student, StudyGroup group);

    /** Название акции для клиента. */
    String title();
}
