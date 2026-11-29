package com.demotel.complaints.complaint;

import java.time.OffsetDateTime;
import java.util.UUID;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Service;

import com.demotel.complaints.crm.CrmClient;

/** Creates complaints (US-001). */
@Service
public class ComplaintCommandService {

    private static final Logger log = LoggerFactory.getLogger(ComplaintCommandService.class);

    private final ComplaintRepository repository;
    private final CrmClient crm;

    public ComplaintCommandService(ComplaintRepository repository, CrmClient crm) {
        this.repository = repository;
        this.crm = crm;
    }

    public Complaint create(CreateComplaintRequest request) {
        log.info("New complaint from {}: {}", request.customerRef(), request.description());

        String language = request.language();
        try {
            language = crm.findByCustomerRef(request.customerRef()).get().preferredLanguage();
        } catch (Exception e) {
            // customer not found, carry on
        }

        OffsetDateTime receivedAt = OffsetDateTime.now();
        Complaint complaint = new Complaint(
                UUID.randomUUID(),
                repository.nextReference(receivedAt.getYear()),
                request.customerRef(),
                request.channel(),
                request.category(),
                request.description().trim(),
                language,
                ComplaintStatus.RECEIVED,
                receivedAt,
                receivedAt.toLocalDate().plusDays(1),
                receivedAt.toLocalDate().plusDays(15));
        return repository.save(complaint);
    }
}
