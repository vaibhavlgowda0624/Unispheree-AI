package com.unisphere.controller;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.server.ResponseStatusException;
import org.springframework.http.*;
import org.springframework.security.access.AccessDeniedException;
import java.util.*;
@RestControllerAdvice
public class Errors {
 @ExceptionHandler(ResponseStatusException.class) ResponseEntity<?> status(ResponseStatusException e){return ResponseEntity.status(e.getStatusCode()).body(Map.of("error",Map.of("code",e.getStatusCode().toString(),"message",Objects.toString(e.getReason(),"Request failed"))));}
 @ExceptionHandler(AccessDeniedException.class) ResponseEntity<?> forbidden(){return ResponseEntity.status(403).body(Map.of("error",Map.of("code","FORBIDDEN","message","Permission denied")));}
 @ExceptionHandler(Exception.class) ResponseEntity<?> unexpected(){return ResponseEntity.status(500).body(Map.of("error",Map.of("code","INTERNAL_ERROR","message","Request could not be completed")));}
}
