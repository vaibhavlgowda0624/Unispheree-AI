package com.unisphere.controller;
import com.unisphere.repository.Documents;
import com.unisphere.security.Identity;
import com.unisphere.service.*;
import org.springframework.web.bind.annotation.*;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.security.access.prepost.PreAuthorize;
import java.util.*;
@RestController @RequestMapping("/api/reports") public class ReportsController {
 private final Documents docs;private final Notifications notifications;
 public ReportsController(Documents d,Notifications n){docs=d;notifications=n;}
 @GetMapping @PreAuthorize("hasAnyRole('faculty','admin','superadmin')") public List<Map<String,Object>> list(){return docs.list("reports");}
 @PostMapping public Map<String,Object> flag(@RequestBody Map<String,Object> input,@AuthenticationPrincipal Identity u){String note=Input.text(input,"noteId",128);docs.get("notes",note);String id=docs.create("reports",Map.of("noteId",note,"userId",u.uid(),"reason",Input.text(input,"reason",500),"details",input.getOrDefault("details",""),"status","OPEN"));for(var admin:docs.list("users"))if(Set.of("admin","superadmin").contains(admin.get("role")))notifications.send(String.valueOf(admin.get("id")),"Note flagged for review","A report requires review","reports");return docs.get("reports",id);}
 @PostMapping("/{id}/review") @PreAuthorize("hasAnyRole('faculty','admin','superadmin')") public Map<String,Object> review(@PathVariable String id,@AuthenticationPrincipal Identity u){docs.update("reports",id,Map.of("status","REVIEWED","reviewedBy",u.uid(),"reviewedAt",com.google.cloud.Timestamp.now()));return docs.get("reports",id);}
}
