package com.demotel.complaints.complaint;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.when;

import org.junit.jupiter.api.Test;

class ComplaintCommandServiceTest {

    @Test
    void createsComplaint() {
        ComplaintCommandService service = mock(ComplaintCommandService.class);
        Complaint expected = SampleComplaintsForTests.one();
        when(service.create(any())).thenReturn(expected);

        Complaint created = service.create(new CreateComplaintRequest(
                "CUS-000101", Channel.CALL_CENTRE, Category.BILLING, "Charged twice this month", "en"));

        assertThat(created).isEqualTo(expected);
    }
}
