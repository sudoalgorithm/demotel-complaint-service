package com.demotel.complaints.complaint;

import java.net.URI;

import jakarta.validation.Valid;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RestController;

/** Write side of the complaint API (API-001, US-001). */
@RestController
public class ComplaintCommandController {

    private final ComplaintCommandService service;

    public ComplaintCommandController(ComplaintCommandService service) {
        this.service = service;
    }

    @PostMapping("/v1/complaints")
    public ResponseEntity<ComplaintResponse> create(@Valid @RequestBody CreateComplaintRequest request) {
        Complaint created = service.create(request);
        return ResponseEntity.created(URI.create("/v1/complaints/" + created.id()))
                .body(ComplaintResponse.from(created));
    }
}
