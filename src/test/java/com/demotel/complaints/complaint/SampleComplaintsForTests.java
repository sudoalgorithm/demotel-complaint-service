package com.demotel.complaints.complaint;

import java.time.LocalDate;
import java.time.OffsetDateTime;
import java.time.ZoneOffset;
import java.util.UUID;

final class SampleComplaintsForTests {
    private SampleComplaintsForTests() {
    }

    static Complaint one() {
        return new Complaint(UUID.fromString("00000000-0000-0000-0000-000000000101"), "CMP-2026-000101",
                "CUS-000101", Channel.CALL_CENTRE, Category.BILLING, "Charged twice this month", "en",
                ComplaintStatus.RECEIVED, OffsetDateTime.of(2026, 11, 26, 10, 0, 0, 0, ZoneOffset.ofHours(4)),
                LocalDate.of(2026, 11, 29), LocalDate.of(2026, 12, 17));
    }
}
