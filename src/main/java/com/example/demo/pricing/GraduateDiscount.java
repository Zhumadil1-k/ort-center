package com.example.demo.pricing;

import com.example.demo.domain.Student;
import com.example.demo.domain.StudyGroup;
import org.springframework.stereotype.Component;

/** Выпускники 11 класса готовятся к ОРТ этого года — скидка 5%. */
@Component
public class GraduateDiscount implements DiscountPolicy {

    @Override
    public int discountPct(Student student, StudyGroup group) {
        return student.getGrade() == 11 ? 5 : 0;
    }

    @Override
    public String title() {
        return "Ученик 11 класса";
    }
}
