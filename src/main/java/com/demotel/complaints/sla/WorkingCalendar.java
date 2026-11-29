package com.demotel.complaints.sla;

import java.time.DayOfWeek;
import java.time.LocalDate;
import java.util.Set;

import org.springframework.stereotype.Component;

/**
 * DemoTel's working week is Sunday to Thursday. Friday and Saturday are the weekend.
 */
@Component
public class WorkingCalendar {

    private static final Set<DayOfWeek> WEEKEND = Set.of(DayOfWeek.FRIDAY, DayOfWeek.SATURDAY);

    // TODO load public holidays from the HR calendar (Eid, National Day). Empty until then.
    private final Set<LocalDate> publicHolidays = Set.of();

    public boolean isWorkingDay(LocalDate date) {
        return !WEEKEND.contains(date.getDayOfWeek()) && !publicHolidays.contains(date);
    }

    /** The date that is the given number of working days after the start date. */
    public LocalDate addWorkingDays(LocalDate start, int workingDays) {
        LocalDate date = start;
        int added = 0;
        while (added < workingDays) {
            date = date.plusDays(1);
            if (isWorkingDay(date)) {
                added++;
            }
        }
        return date;
    }
}
