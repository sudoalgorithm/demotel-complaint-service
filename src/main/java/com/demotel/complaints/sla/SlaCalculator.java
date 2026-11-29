package com.demotel.complaints.sla;

import java.time.LocalDate;

import org.springframework.stereotype.Component;

/**
 * Regulator SLA (synthetic rule): acknowledge within 1 working day, resolve within 15 working days.
 */
@Component
public class SlaCalculator {

    static final int ACKNOWLEDGE_WORKING_DAYS = 1;
    static final int RESOLVE_WORKING_DAYS = 15;

    private final WorkingCalendar calendar;

    public SlaCalculator(WorkingCalendar calendar) {
        this.calendar = calendar;
    }

    public LocalDate acknowledgeBy(LocalDate receivedOn) {
        return calendar.addWorkingDays(receivedOn, ACKNOWLEDGE_WORKING_DAYS);
    }

    public LocalDate resolveBy(LocalDate receivedOn) {
        return calendar.addWorkingDays(receivedOn, RESOLVE_WORKING_DAYS);
    }
}
