package com.demotel.complaints.complaint;

import java.time.LocalDate;
import java.time.OffsetDateTime;
import java.util.UUID;

public record ComplaintResponse(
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

    static ComplaintResponse from(Complaint c) {
        return new ComplaintResponse(c.id(), c.reference(), c.customerRef(), c.channel(), c.category(),
                c.description(), c.language(), c.status(), c.receivedAt(), c.acknowledgeBy(), c.resolveBy());
    }
}
