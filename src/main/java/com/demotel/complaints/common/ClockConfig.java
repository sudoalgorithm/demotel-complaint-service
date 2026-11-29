package com.demotel.complaints.common;

import java.time.Clock;

import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

@Configuration
public class ClockConfig {

    // Used for all "now" calculations, including SLA due dates.
    @Bean
    public Clock clock() {
        return Clock.systemDefaultZone();
    }
}
