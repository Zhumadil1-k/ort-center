package com.example.demo.controller;

import com.example.demo.service.ReferenceService;
import org.springframework.format.annotation.DateTimeFormat;
import org.springframework.web.bind.annotation.*;

import java.time.LocalDate;
import java.util.List;
import java.util.Map;

/**
 * Справочники, филиалы, пробные тесты, отчёты:
 *   GET  /api/lookups
 *   GET  /api/branches
 *   GET  /api/branches/{id}/stats?from=&to=        функция fn_branch_stats
 *   GET  /api/employees/org-chart                   рекурсивный CTE
 *   GET  /api/mock-tests
 *   GET  /api/mock-tests/{id}
 *   GET  /api/audit?table=&limit=
 *   POST /api/reports/refresh-stats?month=          процедура sp_refresh_branch_stats
 */
@RestController
@RequestMapping("/api")
public class ReferenceController {

    private final ReferenceService service;

    public ReferenceController(ReferenceService service) {
        this.service = service;
    }

    @GetMapping("/lookups")
    public Map<String, Object> lookups() {
        return service.lookups();
    }

    @GetMapping("/branches")
    public List<Map<String, Object>> branches() {
        return service.branches();
    }

    @GetMapping("/branches/{id}/stats")
    public Map<String, Object> branchStats(
            @PathVariable int id,
            @RequestParam(defaultValue = "2024-09-01") @DateTimeFormat(iso = DateTimeFormat.ISO.DATE) LocalDate from,
            @RequestParam(required = false) @DateTimeFormat(iso = DateTimeFormat.ISO.DATE) LocalDate to) {
        return service.branchStats(id, from, to == null ? LocalDate.now() : to);
    }

    @GetMapping("/employees/org-chart")
    public List<Map<String, Object>> orgChart() {
        return service.orgChart();
    }

    @GetMapping("/mock-tests")
    public List<Map<String, Object>> mockTests() {
        return service.mockTests();
    }

    @GetMapping("/mock-tests/{id}")
    public Map<String, Object> mockTest(@PathVariable int id) {
        return service.mockTestResults(id);
    }

    @GetMapping("/audit")
    public List<Map<String, Object>> audit(@RequestParam(required = false) String table,
                                           @RequestParam(defaultValue = "100") int limit) {
        return service.audit(table, limit);
    }

    @PostMapping("/reports/refresh-stats")
    public Map<String, Object> refresh(
            @RequestParam(required = false) @DateTimeFormat(iso = DateTimeFormat.ISO.DATE) LocalDate month) {
        return service.refreshStats(month);
    }
}
