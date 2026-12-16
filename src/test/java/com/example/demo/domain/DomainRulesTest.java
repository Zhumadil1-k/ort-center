package com.example.demo.domain;

import com.example.demo.exception.BusinessException;
import com.example.demo.pricing.DiscountCalculator;
import com.example.demo.pricing.EarlyBirdDiscount;
import com.example.demo.pricing.GraduateDiscount;
import com.example.demo.pricing.LoyaltyDiscount;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import java.math.BigDecimal;
import java.time.LocalDate;
import java.util.List;

import static org.junit.jupiter.api.Assertions.*;

/** Unit-тесты доменной модели: без Spring и без базы данных. */
class DomainRulesTest {

    private Student student;
    private StudyGroup group;

    @BeforeEach
    void setUp() {
        student = new Student("Асанов Бакыт", "+996 700 000001", LocalDate.of(2008, 3, 1), Gender.M, "СШ №1", 11);
        student.setId(1);

        Course course = new Course();
        course.setId(10);
        course.setTitle("Математика: интенсив");
        course.setPrice(new BigDecimal("20000"));
        course.setDurationWeeks(10);

        group = new StudyGroup();
        group.setId(100);
        group.setCode("MATH-01");
        group.setCourse(course);
        group.setStatus(GroupStatus.PLANNED);
        group.setStartDate(LocalDate.now().plusDays(30));
        group.setMaxStudents(2);
        group.setEnrolledCount(0);
    }

    @Test
    void equalsAndHashCodeById() {
        Student same = new Student();
        same.setId(1);
        assertEquals(student, same);
        assertEquals(student.hashCode(), same.hashCode());
        assertNotEquals(student, new Student());          // новая сущность без id
        assertTrue(student.toString().contains("Асанов Бакыт"));
    }

    @Test
    void polymorphicRole() {
        List<Person> people = List.of(student, new Teacher(5, "Алиева Айгуль"));
        assertEquals(List.of("Абитуриент", "Преподаватель"), people.stream().map(Person::getRole).toList());
        assertEquals("Асанов Б.", student.getShortName());
    }

    @Test
    void enrollmentPriceWithDiscount() {
        Enrollment e = Enrollment.create(student, group, 10);
        assertEquals(new BigDecimal("18000.00"), e.getFinalPrice());
        assertEquals(e.getFinalPrice(), e.getDebt());
        assertTrue(student.isEnrolledIn(group));
    }

    @Test
    void cannotEnrollTwiceOrIntoFullOrClosedGroup() {
        Enrollment.create(student, group, 0);
        assertThrows(BusinessException.class, () -> Enrollment.create(student, group, 0));

        group.setEnrolledCount(2);
        Student other = new Student();
        other.setId(2);
        assertThrows(BusinessException.class, () -> Enrollment.create(other, group, 0));

        group.setEnrolledCount(0);
        group.setStatus(GroupStatus.FINISHED);
        assertThrows(BusinessException.class, () -> Enrollment.create(other, group, 0));
    }

    @Test
    void paymentsAndOverpayment() {
        Enrollment e = Enrollment.create(student, group, 0);
        e.addPayment(new Payment(new BigDecimal("15000"), PaymentMethod.CARD, PaymentStatus.PAID));
        e.addPayment(new Payment(new BigDecimal("3000"), PaymentMethod.MBANK, PaymentStatus.PENDING));
        assertEquals(0, new BigDecimal("5000").compareTo(e.getDebt()));
        // остаток 5000, из них 3000 уже ждут подтверждения -> больше 2000 платить нельзя
        assertThrows(BusinessException.class,
                () -> e.addPayment(new Payment(new BigDecimal("2500"), PaymentMethod.CARD, PaymentStatus.PENDING)));
    }

    @Test
    void paymentStatusTransitions() {
        Payment p = new Payment(new BigDecimal("1000"), PaymentMethod.MBANK, PaymentStatus.PENDING);
        p.confirm();
        assertEquals(PaymentStatus.PAID, p.getStatus());
        assertThrows(BusinessException.class, p::confirm);
        p.refund();
        assertEquals(PaymentStatus.REFUNDED, p.getStatus());
        assertThrows(BusinessException.class, p::refund);
        assertThrows(IllegalArgumentException.class, () -> new Payment(BigDecimal.ZERO, PaymentMethod.CASH, PaymentStatus.PAID));
    }

    @Test
    void cancelOnlyWithoutPaidPayments() {
        Enrollment e = Enrollment.create(student, group, 0);
        e.addPayment(new Payment(new BigDecimal("100"), PaymentMethod.CASH, PaymentStatus.PAID));
        assertThrows(BusinessException.class, e::cancel);

        Enrollment free = Enrollment.create(new Student(), copyOf(group), 0);
        free.cancel();
        assertEquals(EnrollmentStatus.DROPPED, free.getStatus());
        free.reactivate(5);
        assertEquals(EnrollmentStatus.ACTIVE, free.getStatus());
    }

    @Test
    void bestDiscountStrategyWins() {
        DiscountCalculator calc = new DiscountCalculator(
                List.of(new EarlyBirdDiscount(), new LoyaltyDiscount(), new GraduateDiscount()));
        assertEquals(10, calc.best(student, group).pct());          // старт через 30 дней: ранняя запись
        group.setStartDate(LocalDate.now());
        assertEquals(5, calc.best(student, group).pct());           // осталась скидка 11 класса
        student.setGrade(10);
        assertEquals(0, calc.best(student, group).pct());
    }

    @Test
    void codedEnumFromDatabaseValue() {
        assertEquals(PaymentMethod.MBANK, PaymentMethod.fromCode("mbank"));
        assertEquals("Набор", GroupStatus.fromCode("planned").getTitle());
        assertThrows(IllegalArgumentException.class, () -> PaymentStatus.fromCode("lost"));
    }

    @Test
    void entitySettersValidate() {
        assertThrows(IllegalArgumentException.class, () -> student.setGrade(9));
        assertThrows(IllegalArgumentException.class, () -> student.setTargetScore(300));
        assertThrows(IllegalArgumentException.class, () -> student.setFullName("  "));
    }

    private static StudyGroup copyOf(StudyGroup g) {
        StudyGroup c = new StudyGroup();
        c.setId(g.getId() + 1);
        c.setCode(g.getCode() + "-B");
        c.setCourse(g.getCourse());
        c.setStatus(GroupStatus.ACTIVE);
        c.setStartDate(g.getStartDate());
        return c;
    }
}
