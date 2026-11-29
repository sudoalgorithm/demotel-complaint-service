package com.demotel.complaints.complaint;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;

/** Request body for POST /v1/complaints (API-001). */
public record CreateComplaintRequest(
        @NotBlank String customerRef,
        Channel channel,
        Category category,
        @NotBlank @Size(max = 2000) String description,
        String language) {
}
