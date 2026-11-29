package com.demotel.complaints.common;

import java.net.URI;

import com.demotel.complaints.complaint.ComplaintNotFoundException;
import org.springframework.http.HttpStatus;
import org.springframework.http.ProblemDetail;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.RestControllerAdvice;

@RestControllerAdvice
public class ApiExceptionHandler {

    @ExceptionHandler(ComplaintNotFoundException.class)
    public ProblemDetail handleNotFound(ComplaintNotFoundException ex) {
        ProblemDetail problem = ProblemDetail.forStatusAndDetail(HttpStatus.NOT_FOUND, ex.getMessage());
        problem.setType(URI.create("https://api.demotel.example/problems/complaint-not-found"));
        problem.setTitle("Complaint not found");
        return problem;
    }
}
