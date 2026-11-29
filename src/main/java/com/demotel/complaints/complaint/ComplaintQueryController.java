package com.demotel.complaints.complaint;

import java.util.List;
import java.util.UUID;

import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RestController;

/**
 * Read side of the complaint API (API-002, API-003).
 * Creating a complaint (API-001, US-001) is not implemented yet.
 */
@RestController
public class ComplaintQueryController {

    private final ComplaintQueryService service;

    public ComplaintQueryController(ComplaintQueryService service) {
        this.service = service;
    }

    @GetMapping("/v1/complaints/{id}")
    public ComplaintResponse get(@PathVariable UUID id) {
        return ComplaintResponse.from(service.get(id));
    }

    @GetMapping("/v1/customers/{customerRef}/complaints")
    public List<ComplaintResponse> forCustomer(@PathVariable String customerRef) {
        return service.forCustomer(customerRef).stream().map(ComplaintResponse::from).toList();
    }
}
