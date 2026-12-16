package com.example.demo.domain;

/** Способ оплаты (payments.method). */
public enum PaymentMethod implements CodedEnum {
    CASH("cash", "Наличные"),
    CARD("card", "Карта"),
    TRANSFER("transfer", "Перевод"),
    MBANK("mbank", "MBank");

    private final String code;
    private final String title;

    PaymentMethod(String code, String title) {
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
    public static PaymentMethod fromCode(String code) {
        return CodedEnum.fromCode(PaymentMethod.class, code);
    }
}
