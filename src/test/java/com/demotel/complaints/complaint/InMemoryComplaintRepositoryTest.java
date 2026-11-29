package com.demotel.complaints.complaint;

import static org.assertj.core.api.Assertions.assertThat;

import java.time.LocalDate;
import java.time.OffsetDateTime;
import java.time.ZoneOffset;
import java.util.UUID;

import org.junit.jupiter.api.Test;

class InMemoryComplaintRepositoryTest {

    private final InMemoryComplaintRepository repository = new InMemoryComplaintRepository();

    @Test
    void referencesAreSequentialPerService() {
        assertThat(repository.nextReference(2026)).isEqualTo("CMP-2026-000001");
        assertThat(repository.nextReference(2026)).isEqualTo("CMP-2026-000002");
    }

    @Test
    void findsComplaintsForACustomerNewestFirst() {
        repository.save(complaint("CUS-000101", OffsetDateTime.of(2026, 11, 22, 9, 0, 0, 0, ZoneOffset.ofHours(4))));
        repository.save(complaint("CUS-000101", OffsetDateTime.of(2026, 11, 24, 9, 0, 0, 0, ZoneOffset.ofHours(4))));
        repository.save(complaint("CUS-000999", OffsetDateTime.of(2026, 11, 23, 9, 0, 0, 0, ZoneOffset.ofHours(4))));

        var result = repository.findByCustomerRef("CUS-000101");

        assertThat(result).hasSize(2);
        assertThat(result.get(0).receivedAt().getDayOfMonth()).isEqualTo(24);
    }

    private static Complaint complaint(String customerRef, OffsetDateTime receivedAt) {
        return new Complaint(UUID.randomUUID(), "CMP-TEST", customerRef, Channel.CALL_CENTRE, Category.BILLING,
                "Synthetic test complaint", "en", ComplaintStatus.RECEIVED, receivedAt,
                LocalDate.of(2026, 11, 25), LocalDate.of(2026, 12, 13));
    }
}
