package com.demotel.complaints.crm;

import java.util.Optional;

/**
 * The CRM customer master. The real CRM allows about 50 requests per second for this client.
 */
public interface CrmClient {

    Optional<CustomerSummary> findByCustomerRef(String customerRef);

    Optional<CustomerSummary> findByMsisdn(String msisdn);
}
