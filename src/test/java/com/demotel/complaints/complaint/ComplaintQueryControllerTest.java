package com.demotel.complaints.complaint;

import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import java.time.LocalDate;
import java.time.OffsetDateTime;
import java.time.ZoneOffset;
import java.util.UUID;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.test.web.servlet.MockMvc;

@SpringBootTest
@AutoConfigureMockMvc
class ComplaintQueryControllerTest {

    @Autowired
    private MockMvc mvc;

    @Autowired
    private ComplaintRepository repository;

    @Test
    void returnsAComplaintById() throws Exception {
        UUID id = UUID.randomUUID();
        repository.save(new Complaint(id, "CMP-2026-000777", "CUS-000102", Channel.MOBILE_APP, Category.NETWORK,
                "لا توجد تغطية في المنزل", "ar", ComplaintStatus.RECEIVED,
                OffsetDateTime.of(2026, 11, 26, 10, 0, 0, 0, ZoneOffset.ofHours(4)),
                LocalDate.of(2026, 11, 29), LocalDate.of(2026, 12, 17)));

        mvc.perform(get("/v1/complaints/{id}", id))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.reference").value("CMP-2026-000777"))
                .andExpect(jsonPath("$.description").value("لا توجد تغطية في المنزل"))
                .andExpect(jsonPath("$.acknowledgeBy").value("2026-11-29"));
    }

    @Test
    void unknownComplaintIsAProblem404() throws Exception {
        mvc.perform(get("/v1/complaints/{id}", UUID.fromString("00000000-0000-0000-0000-00000000dead")))
                .andExpect(status().isNotFound())
                .andExpect(jsonPath("$.title").value("Complaint not found"));
    }
}
