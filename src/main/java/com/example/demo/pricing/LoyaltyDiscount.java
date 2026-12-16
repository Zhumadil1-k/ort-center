package com.example.demo.pricing;

import com.example.demo.domain.EnrollmentStatus;
import com.example.demo.domain.Student;
import com.example.demo.domain.StudyGroup;
import org.springframework.stereotype.Component;

/** Постоянный клиент: уже прошёл хотя бы один курс в сети — скидка 15%. */
@Component
public class LoyaltyDiscount implements DiscountPolicy {

    @Override
    public int discountPct(Student student, StudyGroup group) {
        boolean completedBefore = student.getEnrollments().stream()
                .anyMatch(e -> e.getStatus() == EnrollmentStatus.COMPLETED);
        return completedBefore ? 15 : 0;
    }

    @Override
    public String title() {
        return "Постоянный клиент (окончен курс в нашей сети)";
    }
}
