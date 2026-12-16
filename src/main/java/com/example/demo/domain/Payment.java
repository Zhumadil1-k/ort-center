package com.example.demo.domain;

import com.example.demo.exception.BusinessException;

import java.math.BigDecimal;
import java.time.LocalDateTime;

/**
 * Оплата по записи на курс. Переходы статусов:
 *   PENDING --confirm()--> PAID --refund()--> REFUNDED
 *   PENDING --refund()---> REFUNDED (отмена неподтверждённой оплаты)
 */
public class Payment extends BaseEntity {

    private Enrollment enrollment;
    private BigDecimal amount;
    private PaymentMethod method = PaymentMethod.CASH;
    private PaymentStatus status = PaymentStatus.PAID;
    private LocalDateTime paidAt = LocalDateTime.now().withNano(0);
    private String note;

    public Payment() {
    }

    public Payment(BigDecimal amount, PaymentMethod method, PaymentStatus status) {
        setAmount(amount);
        this.method = method;
        this.status = status;
    }

    /** Подтвердить ожидающую оплату (делает администратор). */
    public void confirm() {
        if (status != PaymentStatus.PENDING) {
            throw new BusinessException("Подтвердить можно только оплату в статусе «" + PaymentStatus.PENDING.getTitle() + "»");
        }
        status = PaymentStatus.PAID;
    }

    /** Возврат оплаты. Повторный возврат запрещён. */
    public void refund() {
        if (status == PaymentStatus.REFUNDED) {
            throw new BusinessException("Оплата уже возвращена");
        }
        status = PaymentStatus.REFUNDED;
        note = note == null || note.isBlank() ? "возврат" : note + "; возврат";
    }

    public Enrollment getEnrollment() {
        return enrollment;
    }

    void setEnrollment(Enrollment enrollment) {
        this.enrollment = enrollment;
    }

    public BigDecimal getAmount() {
        return amount;
    }

    public void setAmount(BigDecimal amount) {
        if (amount == null || amount.signum() <= 0) {
            throw new IllegalArgumentException("Сумма оплаты должна быть больше 0");
        }
        this.amount = amount;
    }

    public PaymentMethod getMethod() {
        return method;
    }

    public void setMethod(PaymentMethod method) {
        this.method = method;
    }

    public PaymentStatus getStatus() {
        return status;
    }

    public void setStatus(PaymentStatus status) {
        this.status = status;
    }

    public LocalDateTime getPaidAt() {
        return paidAt;
    }

    public void setPaidAt(LocalDateTime paidAt) {
        this.paidAt = paidAt;
    }

    public String getNote() {
        return note;
    }

    public void setNote(String note) {
        this.note = note;
    }

    @Override
    public String toString() {
        return "Payment{id=" + getId() + ", amount=" + amount + ", method=" + method + ", status=" + status + "}";
    }
}
