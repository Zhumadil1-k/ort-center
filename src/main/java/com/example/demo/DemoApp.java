package com.example.demo;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;

/**
 * ORT Center — сеть образовательных центров подготовки к ОРТ.
 *
 * Слои (пакеты) приложения:
 *  - domain     : доменная модель ООП — сущности (Student, Course, StudyGroup, Enrollment, Payment...),
 *                 наследование BaseEntity -> Person -> Student/Teacher, бизнес-правила внутри сущностей
 *  - repository : интерфейсы CRUD (паттерн Repository); repository.jdbc — реализации на JdbcTemplate
 *  - pricing    : скидки (паттерн Strategy), все стратегии внедряются Spring списком
 *  - service    : бизнес-логика (@Service), транзакции, проверки, отчёты
 *  - controller : REST API — клиентский сценарий (/api/client/**) и админ-панель (/api/**)
 *  - dto        : записи (record) для запросов и ответов API
 *  - exception  : собственные исключения и единый обработчик ошибок
 *  - config     : CORS и кодировка JSON
 *
 * Все зависимости передаются через конструктор (Constructor Injection).
 * Фронтенд (React) собирается в src/main/resources/static и открывается на http://localhost:8080
 */
@SpringBootApplication
public class DemoApp {

    public static void main(String[] args) {
        SpringApplication.run(DemoApp.class, args);
    }
}
