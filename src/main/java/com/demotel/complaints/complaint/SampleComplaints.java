package com.demotel.complaints.complaint;

import java.time.Clock;
import java.time.LocalDate;
import java.time.OffsetDateTime;
import java.util.UUID;

import com.demotel.complaints.sla.SlaCalculator;
import org.springframework.boot.CommandLineRunner;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.context.annotation.Profile;

/** Synthetic complaints for local runs. Every value is invented. */
@Configuration
@Profile("local")
public class SampleComplaints {

    @Bean
    CommandLineRunner seed(ComplaintRepository repository, SlaCalculator sla, Clock clock) {
        return args -> {
            OffsetDateTime now = OffsetDateTime.now(clock);
            LocalDate today = now.toLocalDate();
            repository.save(new Complaint(UUID.fromString("00000000-0000-0000-0000-000000000001"),
                    repository.nextReference(now.getYear()), "CUS-000101", Channel.CALL_CENTRE, Category.BILLING,
                    "Charged twice for the same data bundle this month.", "en", ComplaintStatus.ACKNOWLEDGED,
                    now, sla.acknowledgeBy(today), sla.resolveBy(today)));
            repository.save(new Complaint(UUID.fromString("00000000-0000-0000-0000-000000000002"),
                    repository.nextReference(now.getYear()), "CUS-000102", Channel.MOBILE_APP, Category.NETWORK,
                    "لا توجد تغطية في المنزل منذ ثلاثة أيام", "ar", ComplaintStatus.RECEIVED,
                    now, sla.acknowledgeBy(today), sla.resolveBy(today)));
        };
    }
}
