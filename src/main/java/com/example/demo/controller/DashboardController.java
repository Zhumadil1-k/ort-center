package com.example.demo.controller;

import com.example.demo.service.DashboardService;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import java.util.List;
import java.util.Map;

/** Аналитика для главной страницы: /api/dashboard/... */
@RestController
@RequestMapping("/api/dashboard")
public class DashboardController {

    private final DashboardService service;

    public DashboardController(DashboardService service) {
        this.service = service;
    }

    @GetMapping("/summary")
    public Map<String, Object> summary() {
        return service.summary();
    }

    @GetMapping("/revenue")
    public List<Map<String, Object>> revenue() {
        return service.revenueByMonth();
    }

    @GetMapping("/subjects")
    public List<Map<String, Object>> subjects() {
        return service.subjects();
    }

    @GetMapping("/branches")
    public List<Map<String, Object>> branches() {
        return service.branchReport();
    }

    @GetMapping("/top-students")
    public List<Map<String, Object>> topStudents(@RequestParam(defaultValue = "10") int limit) {
        return service.topStudents(limit);
    }

    @GetMapping("/ort-distribution")
    public List<Map<String, Object>> ortDistribution() {
        return service.ortDistribution();
    }

    @GetMapping("/activity")
    public List<Map<String, Object>> activity() {
        return service.recentActivity();
    }
}
