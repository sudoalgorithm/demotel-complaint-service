package com.demotel.complaints.complaint;

import java.util.UUID;

public class ComplaintNotFoundException extends RuntimeException {

    public ComplaintNotFoundException(UUID id) {
        super("No complaint with id " + id);
    }
}
