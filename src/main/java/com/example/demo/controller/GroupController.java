package com.example.demo.controller;

import com.example.demo.service.GroupService;
import org.springframework.web.bind.annotation.*;

import java.util.List;
import java.util.Map;

/**
 * Учебные группы: /api/groups
 *   GET   /api/groups?status=&branchId=&subjectId=
 *   GET   /api/groups/{id}
 *   GET   /api/groups/{id}/check?studentId=     проверка бизнес-правила (функция fn_check_enrollment)
 *   PATCH /api/groups/{id}/status  {"status":"cancelled"}
 */
@RestController
@RequestMapping("/api/groups")
public class GroupController {

    private final GroupService service;

    public GroupController(GroupService service) {
        this.service = service;
    }

    @GetMapping
    public List<Map<String, Object>> list(@RequestParam(required = false) String status,
                                          @RequestParam(required = false) Integer branchId,
                                          @RequestParam(required = false) Integer subjectId) {
        return service.list(status, branchId, subjectId);
    }

    @GetMapping("/{id}")
    public Map<String, Object> get(@PathVariable int id) {
        return service.details(id);
    }

    @GetMapping("/{id}/check")
    public Map<String, Object> check(@PathVariable int id, @RequestParam int studentId) {
        return service.checkEnrollment(id, studentId);
    }

    @PatchMapping("/{id}/status")
    public Map<String, Object> status(@PathVariable int id, @RequestBody Map<String, String> body) {
        return service.changeStatus(id, body.get("status"));
    }
}
