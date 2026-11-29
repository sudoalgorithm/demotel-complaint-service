package com.demotel.complaints.sla;

import static org.assertj.core.api.Assertions.assertThat;

import java.time.LocalDate;

import org.junit.jupiter.api.Test;

class SlaCalculatorTest {

    private final SlaCalculator sla = new SlaCalculator(new WorkingCalendar());

    @Test
    void complaintOnThursdayIsAcknowledgedBySunday() {
        assertThat(sla.acknowledgeBy(LocalDate.of(2026, 11, 26))).isEqualTo(LocalDate.of(2026, 11, 29));
    }

    @Test
    void complaintOnSundayIsResolvedWithinFifteenWorkingDays() {
        // Sun 22 Nov + 15 working days = three full working weeks = Sun 13 Dec
        assertThat(sla.resolveBy(LocalDate.of(2026, 11, 22))).isEqualTo(LocalDate.of(2026, 12, 13));
    }
}
