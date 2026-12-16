package com.example.demo.controller;

import com.example.demo.dto.CabinetDto;
import com.example.demo.dto.ClientEnrollRequest;
import com.example.demo.dto.ClientPaymentRequest;
import com.example.demo.dto.CourseOfferDto;
import com.example.demo.dto.EnrollmentDto;
import com.example.demo.dto.LoginRequest;
import com.example.demo.dto.PaymentDto;
import com.example.demo.dto.StudentDto;
import com.example.demo.dto.StudentRequest;
import com.example.demo.service.ClientService;
import jakarta.validation.Valid;
import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.*;

import java.util.List;

/**
 * Клиентский сценарий (сайт для абитуриентов):
 *   GET  /api/client/catalog?studentId=                            каталог курсов и групп (+ персональная скидка)
 *   POST /api/client/register                                       регистрация (201)
 *   POST /api/client/login                                          вход по телефону
 *   GET  /api/client/students/{id}/cabinet                          личный кабинет
 *   PUT  /api/client/students/{id}                                  изменить профиль
 *   POST /api/client/students/{id}/enrollments                      записаться в группу (201)
 *   POST /api/client/students/{id}/enrollments/{eid}/cancel         отменить запись
 *   POST /api/client/students/{id}/enrollments/{eid}/payments       онлайн-оплата (201, ждёт подтверждения)
 */
@RestController
@RequestMapping("/api/client")
public class ClientController {

    private final ClientService service;

    public ClientController(ClientService service) {
        this.service = service;
    }

    @GetMapping("/catalog")
    public List<CourseOfferDto> catalog(@RequestParam(required = false) Integer studentId) {
        return service.catalog(studentId);
    }

    @PostMapping("/register")
    @ResponseStatus(HttpStatus.CREATED)
    public StudentDto register(@Valid @RequestBody StudentRequest request) {
        return service.register(request);
    }

    @PostMapping("/login")
    public StudentDto login(@Valid @RequestBody LoginRequest request) {
        return service.login(request.phone());
    }

    @GetMapping("/students/{id}/cabinet")
    public CabinetDto cabinet(@PathVariable int id) {
        return service.cabinet(id);
    }

    @PutMapping("/students/{id}")
    public StudentDto updateProfile(@PathVariable int id, @Valid @RequestBody StudentRequest request) {
        return service.updateProfile(id, request);
    }

    @PostMapping("/students/{id}/enrollments")
    @ResponseStatus(HttpStatus.CREATED)
    public EnrollmentDto enroll(@PathVariable int id, @Valid @RequestBody ClientEnrollRequest request) {
        return service.enroll(id, request.groupId());
    }

    @PostMapping("/students/{id}/enrollments/{enrollmentId}/cancel")
    public EnrollmentDto cancel(@PathVariable int id, @PathVariable int enrollmentId) {
        return service.cancel(id, enrollmentId);
    }

    @PostMapping("/students/{id}/enrollments/{enrollmentId}/payments")
    @ResponseStatus(HttpStatus.CREATED)
    public PaymentDto pay(@PathVariable int id, @PathVariable int enrollmentId,
                          @Valid @RequestBody ClientPaymentRequest request) {
        return service.pay(id, enrollmentId, request);
    }
}
