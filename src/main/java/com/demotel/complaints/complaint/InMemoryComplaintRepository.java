package com.demotel.complaints.complaint;

import java.util.Comparator;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.atomic.AtomicInteger;

import org.springframework.stereotype.Repository;

/**
 * Phase 1 keeps complaints in memory. The LLD moves this to PostgreSQL in release 0.4.
 */
@Repository
public class InMemoryComplaintRepository implements ComplaintRepository {

    private final Map<UUID, Complaint> store = new ConcurrentHashMap<>();
    private final AtomicInteger sequence = new AtomicInteger();

    @Override
    public Complaint save(Complaint complaint) {
        store.put(complaint.id(), complaint);
        return complaint;
    }

    @Override
    public Optional<Complaint> findById(UUID id) {
        return Optional.ofNullable(store.get(id));
    }

    @Override
    public List<Complaint> findByCustomerRef(String customerRef) {
        return store.values().stream()
                .filter(c -> c.customerRef().equals(customerRef))
                .sorted(Comparator.comparing(Complaint::receivedAt).reversed())
                .toList();
    }

    @Override
    public String nextReference(int year) {
        return "CMP-%d-%06d".formatted(year, sequence.incrementAndGet());
    }
}
