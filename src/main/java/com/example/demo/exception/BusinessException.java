package com.example.demo.exception;

/**
 * Нарушение бизнес-правила (группа заполнена, переплата, отмена оплаченного курса...).
 * GlobalExceptionHandler превращает его в HTTP 409 Conflict.
 */
public class BusinessException extends RuntimeException {

    public BusinessException(String message) {
        super(message);
    }
}
