package com.demotel.complaints.crm;

/** What the complaint service needs from the CRM customer master. */
public record CustomerSummary(String customerRef, String preferredLanguage, String segment) {
}
