package com.unisphere.controller;
import com.unisphere.repository.Documents;
import com.unisphere.security.Identity;
import com.unisphere.storage.FileStorage;
import org.springframework.web.bind.annotation.*;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.web.multipart.MultipartFile;
import org.springframework.http.*;
import org.springframework.web.server.ResponseStatusException;
import java.util.*;
@RestController @RequestMapping("/api/assignments/{assignmentId}/submissions") public class SubmissionsController {
 private final Documents docs;private final FileStorage storage;
 public SubmissionsController(Documents d,FileStorage s){docs=d;storage=s;}
 @GetMapping public List<Map<String,Object>> list(@PathVariable String assignmentId,@AuthenticationPrincipal Identity u){var assignment=docs.get("assignments",assignmentId);boolean reviewer=u.uid().equals(assignment.get("ownerId"))||Set.of("admin","superadmin").contains(u.role());return docs.list("submissions").stream().filter(s->assignmentId.equals(s.get("assignmentId"))&&(reviewer||u.uid().equals(s.get("studentId")))).toList();}
 @PostMapping(consumes=MediaType.MULTIPART_FORM_DATA_VALUE) @PreAuthorize("hasRole('student')") public Map<String,Object> submit(@PathVariable String assignmentId,@RequestParam MultipartFile file,@AuthenticationPrincipal Identity u)throws Exception{docs.get("assignments",assignmentId);byte[] bytes=storage.bytes(file);String path=storage.save(file.getOriginalFilename(),bytes);try{return docs.get("submissions",docs.create("submissions",Map.of("assignmentId",assignmentId,"studentId",u.uid(),"filePath",path,"submittedAt",com.google.cloud.Timestamp.now(),"status","SUBMITTED")));}catch(Exception e){storage.delete(path);throw e;}}
}
