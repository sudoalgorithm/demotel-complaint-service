package com.demotel.complaints.crm;

import java.util.Map;
import java.util.Optional;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Component;

/** Stand-in for the CRM until the integration is built. Synthetic customers only. */
@Component
public class StubCrmClient implements CrmClient {

    private static final Logger log = LoggerFactory.getLogger(StubCrmClient.class);

    private static final Map<String, CustomerSummary> BY_REF = Map.of(
            "CUS-000101", new CustomerSummary("CUS-000101", "en", "CONSUMER"),
            "CUS-000102", new CustomerSummary("CUS-000102", "ar", "CONSUMER"),
            "CUS-000103", new CustomerSummary("CUS-000103", "ar", "BUSINESS"));

    private static final Map<String, String> REF_BY_MSISDN = Map.of(
            "+971500000101", "CUS-000101",
            "+971500000102", "CUS-000102",
            "+971500000103", "CUS-000103");

    @Override
    public Optional<CustomerSummary> findByCustomerRef(String customerRef) {
        return Optional.ofNullable(BY_REF.get(customerRef));
    }

    @Override
    public Optional<CustomerSummary> findByMsisdn(String msisdn) {
        log.info("CRM lookup for msisdn {}", msisdn);
        return Optional.ofNullable(REF_BY_MSISDN.get(msisdn)).map(BY_REF::get);
    }
}
