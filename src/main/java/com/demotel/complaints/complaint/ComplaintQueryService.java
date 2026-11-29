package com.demotel.complaints.complaint;

import java.util.List;
import java.util.UUID;

import org.springframework.stereotype.Service;

@Service
public class ComplaintQueryService {

    private final ComplaintRepository repository;

    public ComplaintQueryService(ComplaintRepository repository) {
        this.repository = repository;
    }

    public Complaint get(UUID id) {
        return repository.findById(id).orElseThrow(() -> new ComplaintNotFoundException(id));
    }

    public List<Complaint> forCustomer(String customerRef) {
        return repository.findByCustomerRef(customerRef);
    }
}
