package com.example.demo.pricing;

import com.example.demo.domain.Student;
import com.example.demo.domain.StudyGroup;
import org.springframework.stereotype.Component;

import java.util.Comparator;
import java.util.List;

/**
 * Выбирает лучшую из доступных скидок (скидки не суммируются).
 * Spring сам находит все бины DiscountPolicy и передаёт их в конструктор (IoC / DI).
 */
@Component
public class DiscountCalculator {

    private final List<DiscountPolicy> policies;

    public DiscountCalculator(List<DiscountPolicy> policies) {
        this.policies = policies;
    }

    public Discount best(Student student, StudyGroup group) {
        return policies.stream()
                .map(p -> new Discount(p.discountPct(student, group), p.title()))
                .filter(d -> d.pct() > 0)
                .max(Comparator.comparingInt(Discount::pct))
                .orElse(Discount.NONE);
    }

    /** Итоговая скидка: процент и название акции. */
    public record Discount(int pct, String title) {
        public static final Discount NONE = new Discount(0, null);
    }
}
