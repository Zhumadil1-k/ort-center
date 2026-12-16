package com.example.demo.domain;

/**
 * Перечисление, у которого есть код для базы данных и русское название для интерфейса.
 * Общий интерфейс позволяет одной статической функцией переводить строку из БД в enum.
 */
public interface CodedEnum {

    String getCode();

    String getTitle();

    static <E extends Enum<E> & CodedEnum> E fromCode(Class<E> type, String code) {
        for (E e : type.getEnumConstants()) {
            if (e.getCode().equalsIgnoreCase(code)) {
                return e;
            }
        }
        throw new IllegalArgumentException("Недопустимое значение " + type.getSimpleName() + ": " + code);
    }
}
