package com.demotel.complaints.complaint;

import java.util.List;
import java.util.Optional;
import java.util.UUID;

public interface ComplaintRepository {

    Complaint save(Complaint complaint);

    Optional<Complaint> findById(UUID id);

    List<Complaint> findByCustomerRef(String customerRef);

    /** Next human-readable reference, for example CMP-2026-000042. */
    String nextReference(int year);
}
