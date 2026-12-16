package com.example.demo.domain;

/** Статус оплаты (payments.status). */
public enum PaymentStatus implements CodedEnum {
    PAID("paid", "Проведена"),
    PENDING("pending", "Ожидает подтверждения"),
    REFUNDED("refunded", "Возвращена");

    private final String code;
    private final String title;

    PaymentStatus(String code, String title) {
        this.code = code;
        this.title = title;
    }

    @Override
    public String getCode() {
        return code;
    }

    @Override
    public String getTitle() {
        return title;
    }

    /** Значение из базы ("paid") -> константа enum (PAID). */
    public static PaymentStatus fromCode(String code) {
        return CodedEnum.fromCode(PaymentStatus.class, code);
    }
}
