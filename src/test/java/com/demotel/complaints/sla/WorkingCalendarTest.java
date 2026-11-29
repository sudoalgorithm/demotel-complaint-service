package com.demotel.complaints.sla;

import static org.assertj.core.api.Assertions.assertThat;

import java.time.LocalDate;

import org.junit.jupiter.api.Test;

class WorkingCalendarTest {

    private final WorkingCalendar calendar = new WorkingCalendar();

    // 26 Nov 2026 is a Thursday.
    private static final LocalDate THURSDAY = LocalDate.of(2026, 11, 26);

    @Test
    void sundayToThursdayAreWorkingDays() {
        assertThat(calendar.isWorkingDay(LocalDate.of(2026, 11, 22))).isTrue();  // Sunday
        assertThat(calendar.isWorkingDay(THURSDAY)).isTrue();
    }

    @Test
    void fridayAndSaturdayAreTheWeekend() {
        assertThat(calendar.isWorkingDay(LocalDate.of(2026, 11, 27))).isFalse(); // Friday
        assertThat(calendar.isWorkingDay(LocalDate.of(2026, 11, 28))).isFalse(); // Saturday
    }

    @Test
    void oneWorkingDayAfterThursdayIsSunday() {
        assertThat(calendar.addWorkingDays(THURSDAY, 1)).isEqualTo(LocalDate.of(2026, 11, 29));
    }

    @Test
    void fiveWorkingDaysIsOneCalendarWeek() {
        assertThat(calendar.addWorkingDays(THURSDAY, 5)).isEqualTo(LocalDate.of(2026, 12, 3));
    }
}
