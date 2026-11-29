package com.demotel.complaints.complaint;

import java.time.LocalDate;
import java.time.OffsetDateTime;
import java.util.UUID;

/**
 * A customer complaint. customerRef is the CRM's opaque customer reference (CUS-nnnnnn),
 * never the mobile number or national ID.
 */
public record Complaint(
        UUID id,
        String reference,
        String customerRef,
        Channel channel,
        Category category,
        String description,
        String language,
        ComplaintStatus status,
        OffsetDateTime receivedAt,
        LocalDate acknowledgeBy,
        LocalDate resolveBy) {
}
