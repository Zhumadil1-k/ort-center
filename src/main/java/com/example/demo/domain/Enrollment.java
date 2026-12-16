package com.example.demo.domain;

import com.example.demo.exception.BusinessException;

import java.math.BigDecimal;
import java.time.LocalDate;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;

/**
 * Запись абитуриента в группу — класс-связка N:M (Student <-> StudyGroup) с собственными атрибутами.
 * Запись 1:N оплаты. Здесь живут правила: долг, переплата, отмена записи.
 */
public class Enrollment extends BaseEntity {

    private Student student;
    private StudyGroup group;
    private LocalDate enrolledOn = LocalDate.now();
    private EnrollmentStatus status = EnrollmentStatus.ACTIVE;
    private int discountPct;
    private BigDecimal finalPrice = BigDecimal.ZERO;
    private final List<Payment> payments = new ArrayList<>();

    /**
     * Фабричный метод: новая запись с проверкой правил группы.
     * Цена считается от цены курса со скидкой.
     */
    public static Enrollment create(Student student, StudyGroup group, int discountPct) {
        checkGroupOpen(group);
        if (student.isEnrolledIn(group)) {
            throw new BusinessException("Вы уже записаны в группу " + group.getCode());
        }
        Enrollment e = new Enrollment();
        e.student = student;
        e.group = group;
        e.discountPct = discountPct;
        e.finalPrice = group.getCourse().priceWithDiscount(discountPct);
        student.addEnrollment(e);
        return e;
    }

    /** Повторная запись после отмены: в базе пара (ученик, группа) уникальна, поэтому старая запись оживает. */
    public void reactivate(int newDiscountPct) {
        if (status != EnrollmentStatus.DROPPED) {
            throw new BusinessException("Вы уже записаны в группу " + group.getCode());
        }
        checkGroupOpen(group);
        status = EnrollmentStatus.ACTIVE;
        discountPct = newDiscountPct;
        finalPrice = group.getCourse().priceWithDiscount(newDiscountPct);
        enrolledOn = LocalDate.now();
    }

    private static void checkGroupOpen(StudyGroup group) {
        if (!group.isOpenForEnrollment()) {
            throw new BusinessException("Запись в группу " + group.getCode() + " закрыта: " + group.getStatus().getTitle());
        }
        if (!group.hasFreeSeats()) {
            throw new BusinessException("В группе " + group.getCode() + " нет свободных мест");
        }
    }

    // ---------- деньги ----------

    /** Сумма проведённых оплат. */
    public BigDecimal getPaidAmount() {
        return sum(PaymentStatus.PAID);
    }

    /** Сумма оплат, ожидающих подтверждения администратором. */
    public BigDecimal getPendingAmount() {
        return sum(PaymentStatus.PENDING);
    }

    /** Остаток к оплате (без учёта ожидающих). */
    public BigDecimal getDebt() {
        return finalPrice.subtract(getPaidAmount()).max(BigDecimal.ZERO);
    }

    public boolean isFullyPaid() {
        return getDebt().signum() == 0;
    }

    /** Добавить оплату. Нельзя платить за выбывшую запись и нельзя переплатить. */
    public void addPayment(Payment payment) {
        if (payment.isNew()) {
            if (status == EnrollmentStatus.DROPPED) {
                throw new BusinessException("Нельзя оплатить отменённую запись");
            }
            BigDecimal canPay = getDebt().subtract(getPendingAmount());
            if (payment.getAmount().compareTo(canPay) > 0) {
                throw new BusinessException("Сумма превышает остаток к оплате (" + canPay.max(BigDecimal.ZERO) + " сом)");
            }
        }
        payment.setEnrollment(this);
        payments.add(payment);
    }

    /** Отмена записи абитуриентом: только активная и без проведённых оплат. */
    public void cancel() {
        if (status != EnrollmentStatus.ACTIVE) {
            throw new BusinessException("Отменить можно только активную запись");
        }
        if (getPaidAmount().signum() > 0) {
            throw new BusinessException("По записи есть проведённые оплаты — обратитесь к администратору для возврата");
        }
        status = EnrollmentStatus.DROPPED;
    }

    private BigDecimal sum(PaymentStatus st) {
        return payments.stream()
                .filter(p -> p.getStatus() == st)
                .map(Payment::getAmount)
                .reduce(BigDecimal.ZERO, BigDecimal::add);
    }

    // ---------- геттеры / сеттеры ----------

    public List<Payment> getPayments() {
        return Collections.unmodifiableList(payments);
    }

    public Student getStudent() {
        return student;
    }

    public void setStudent(Student student) {
        this.student = student;
    }

    public StudyGroup getGroup() {
        return group;
    }

    public void setGroup(StudyGroup group) {
        this.group = group;
    }

    public LocalDate getEnrolledOn() {
        return enrolledOn;
    }

    public void setEnrolledOn(LocalDate enrolledOn) {
        this.enrolledOn = enrolledOn;
    }

    public EnrollmentStatus getStatus() {
        return status;
    }

    public void setStatus(EnrollmentStatus status) {
        this.status = status;
    }

    public int getDiscountPct() {
        return discountPct;
    }

    public void setDiscountPct(int discountPct) {
        this.discountPct = discountPct;
    }

    public BigDecimal getFinalPrice() {
        return finalPrice;
    }

    public void setFinalPrice(BigDecimal finalPrice) {
        this.finalPrice = finalPrice;
    }

    @Override
    public String toString() {
        return "Enrollment{id=" + getId() + ", student=" + (student == null ? null : student.getId())
                + ", group=" + (group == null ? null : group.getCode()) + ", status=" + status
                + ", finalPrice=" + finalPrice + "}";
    }
}
