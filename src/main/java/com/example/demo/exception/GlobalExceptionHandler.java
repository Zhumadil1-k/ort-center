package com.example.demo.exception;

import org.postgresql.util.PSQLException;
import org.springframework.dao.DataAccessException;
import org.springframework.dao.DataIntegrityViolationException;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.MethodArgumentNotValidException;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.RestControllerAdvice;

import java.util.LinkedHashMap;
import java.util.Map;
import java.util.stream.Collectors;

/**
 * Превращает исключения в понятный JSON {"error": "..."}.
 * Ошибки из PostgreSQL (CHECK, UNIQUE, FK, RAISE EXCEPTION в триггерах и процедурах)
 * передаются на фронтенд с исходным текстом сообщения из базы.
 */
@RestControllerAdvice
public class GlobalExceptionHandler {

    @ExceptionHandler(NotFoundException.class)
    public ResponseEntity<Map<String, Object>> notFound(NotFoundException e) {
        return body(HttpStatus.NOT_FOUND, e.getMessage(), null);
    }

    /** Нарушено бизнес-правило доменной модели (группа заполнена, переплата...). */
    @ExceptionHandler(BusinessException.class)
    public ResponseEntity<Map<String, Object>> business(BusinessException e) {
        return body(HttpStatus.CONFLICT, e.getMessage(), null);
    }

    /** Неверное значение, отклонённое сеттером сущности или enum. */
    @ExceptionHandler(IllegalArgumentException.class)
    public ResponseEntity<Map<String, Object>> badRequest(IllegalArgumentException e) {
        return body(HttpStatus.BAD_REQUEST, e.getMessage(), null);
    }

    /** Ошибки валидации @Valid: возвращаем поле -> сообщение. */
    @ExceptionHandler(MethodArgumentNotValidException.class)
    public ResponseEntity<Map<String, Object>> validation(MethodArgumentNotValidException e) {
        Map<String, String> fields = e.getBindingResult().getFieldErrors().stream()
                .collect(Collectors.toMap(f -> f.getField(),
                        f -> String.valueOf(f.getDefaultMessage()), (a, b) -> a, LinkedHashMap::new));
        return body(HttpStatus.BAD_REQUEST, "Проверьте введённые данные", fields);
    }

    /** Тело запроса не является корректным JSON (или неверный тип поля). */
    @ExceptionHandler(org.springframework.http.converter.HttpMessageNotReadableException.class)
    public ResponseEntity<Map<String, Object>> unreadable(Exception e) {
        return body(HttpStatus.BAD_REQUEST, "Некорректный JSON в теле запроса", null);
    }

    /** Нарушение ограничений целостности: UNIQUE, FK, CHECK, NOT NULL. */
    @ExceptionHandler(DataIntegrityViolationException.class)
    public ResponseEntity<Map<String, Object>> integrity(DataIntegrityViolationException e) {
        return body(HttpStatus.CONFLICT, dbMessage(e), null);
    }

    /** Прочие ошибки базы, в том числе RAISE EXCEPTION из триггеров и процедур. */
    @ExceptionHandler(DataAccessException.class)
    public ResponseEntity<Map<String, Object>> database(DataAccessException e) {
        return body(HttpStatus.BAD_REQUEST, dbMessage(e), null);
    }

    /** Достаёт текст сообщения сервера PostgreSQL без технических префиксов. */
    private String dbMessage(DataAccessException e) {
        Throwable t = e;
        while (t != null) {
            if (t instanceof PSQLException p && p.getServerErrorMessage() != null) {
                String msg = p.getServerErrorMessage().getMessage();
                String detail = p.getServerErrorMessage().getDetail();
                return detail != null ? msg + " (" + detail + ")" : msg;
            }
            t = t.getCause();
        }
        return e.getMostSpecificCause().getMessage();
    }

    private ResponseEntity<Map<String, Object>> body(HttpStatus status, String message, Object fields) {
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("status", status.value());
        m.put("error", message);
        if (fields != null) {
            m.put("fields", fields);
        }
        return ResponseEntity.status(status).body(m);
    }
}
