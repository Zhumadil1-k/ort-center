package com.example.demo.controller;

import com.example.demo.dto.PageResult;
import com.example.demo.dto.StudentRequest;
import com.example.demo.service.StudentService;
import jakarta.validation.Valid;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.Map;

/**
 * REST API абитуриентов: /api/students
 *   GET    /api/students?q=&grade=&city=&sort=&page=&size=   поиск с пагинацией
 *   GET    /api/students/{id}                                 карточка ученика
 *   POST   /api/students                                      добавить (201)
 *   PUT    /api/students/{id}                                 изменить
 *   DELETE /api/students/{id}                                 удалить (204), 400 если есть оплаты
 */
@RestController
@RequestMapping("/api/students")
public class StudentController {

    private final StudentService service;

    public StudentController(StudentService service) {
        this.service = service;
    }

    @GetMapping
    public PageResult<Map<String, Object>> search(@RequestParam(required = false) String q,
                                                  @RequestParam(required = false) Integer grade,
                                                  @RequestParam(required = false) String city,
                                                  @RequestParam(required = false) String sort,
                                                  @RequestParam(defaultValue = "0") int page,
                                                  @RequestParam(defaultValue = "20") int size) {
        return service.search(q, grade, city, sort, page, size);
    }

    @GetMapping("/{id}")
    public Map<String, Object> get(@PathVariable int id) {
        return service.details(id);
    }

    @PostMapping
    public ResponseEntity<Map<String, Object>> create(@Valid @RequestBody StudentRequest request) {
        return ResponseEntity.status(HttpStatus.CREATED).body(service.create(request));
    }

    @PutMapping("/{id}")
    public Map<String, Object> update(@PathVariable int id, @Valid @RequestBody StudentRequest request) {
        return service.update(id, request);
    }

    @DeleteMapping("/{id}")
    public ResponseEntity<Void> delete(@PathVariable int id) {
        service.delete(id);
        return ResponseEntity.noContent().build();
    }
}
