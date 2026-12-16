package com.example.demo.pricing;

import com.example.demo.domain.Student;
import com.example.demo.domain.StudyGroup;
import org.springframework.stereotype.Component;

/** Ранняя запись: за 14 и более дней до старта группы — скидка 10%. */
@Component
public class EarlyBirdDiscount implements DiscountPolicy {

    static final int DAYS_BEFORE_START = 14;

    @Override
    public int discountPct(Student student, StudyGroup group) {
        return group.daysUntilStart() >= DAYS_BEFORE_START ? 10 : 0;
    }

    @Override
    public String title() {
        return "Ранняя запись (за " + DAYS_BEFORE_START + "+ дней до старта)";
    }
}
