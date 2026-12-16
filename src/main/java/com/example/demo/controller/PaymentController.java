package com.example.demo.controller;

import com.example.demo.dto.EnrollmentRequest;
import com.example.demo.dto.PageResult;
import com.example.demo.dto.PaymentRequest;
import com.example.demo.service.PaymentService;
import jakarta.validation.Valid;
import org.springframework.format.annotation.DateTimeFormat;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.time.LocalDate;
import java.util.Map;

/**
 * Оплаты и записи на курсы.
 *   GET    /api/payments?status=&method=&branchId=&from=&to=&q=&page=&size=
 *   GET    /api/payments/methods
 *   POST   /api/payments                       новая оплата
 *   POST   /api/payments/{id}/refund           возврат
 *   POST   /api/payments/{id}/confirm          подтвердить pending
 *   DELETE /api/payments/{id}                  удалить (триггер запрещает для paid)
 *   POST   /api/enrollments                    запись на курс (процедура sp_enroll_student)
 *   PATCH  /api/enrollments/{id}/status
 */
@RestController
@RequestMapping("/api")
public class PaymentController {

    private final PaymentService service;

    public PaymentController(PaymentService service) {
        this.service = service;
    }

    @GetMapping("/payments")
    public PageResult<Map<String, Object>> search(
            @RequestParam(required = false) String status,
            @RequestParam(required = false) String method,
            @RequestParam(required = false) Integer branchId,
            @RequestParam(required = false) @DateTimeFormat(iso = DateTimeFormat.ISO.DATE) LocalDate from,
            @RequestParam(required = false) @DateTimeFormat(iso = DateTimeFormat.ISO.DATE) LocalDate to,
            @RequestParam(required = false) String q,
            @RequestParam(defaultValue = "0") int page,
            @RequestParam(defaultValue = "20") int size) {
        return service.search(status, method, branchId, from, to, q, page, size);
    }

    @GetMapping("/payments/methods")
    public Map<String, Object> methods() {
        return service.methodsShare();
    }

    @PostMapping("/payments")
    public ResponseEntity<Map<String, Object>> create(@Valid @RequestBody PaymentRequest request) {
        return ResponseEntity.status(HttpStatus.CREATED).body(service.create(request));
    }

    @PostMapping("/payments/{id}/refund")
    public Map<String, Object> refund(@PathVariable int id) {
        return service.refund(id);
    }

    @PostMapping("/payments/{id}/confirm")
    public Map<String, Object> confirm(@PathVariable int id) {
        return service.confirm(id);
    }

    @DeleteMapping("/payments/{id}")
    public ResponseEntity<Void> delete(@PathVariable int id) {
        service.delete(id);
        return ResponseEntity.noContent().build();
    }

    @PostMapping("/enrollments")
    public ResponseEntity<Map<String, Object>> enroll(@Valid @RequestBody EnrollmentRequest request) {
        return ResponseEntity.status(HttpStatus.CREATED).body(service.enroll(request));
    }

    @PatchMapping("/enrollments/{id}/status")
    public Map<String, Object> enrollmentStatus(@PathVariable int id, @RequestBody Map<String, String> body) {
        return service.changeEnrollmentStatus(id, body.get("status"));
    }
}
