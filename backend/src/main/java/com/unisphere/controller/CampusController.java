package com.unisphere.controller;
import com.unisphere.repository.Documents;
import com.unisphere.security.Identity;
import com.unisphere.service.Input;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.server.ResponseStatusException;
import org.springframework.http.HttpStatus;
import com.google.cloud.firestore.FieldValue;
import java.util.*;

@RestController @RequestMapping("/api")
public class CampusController {
 private final Documents docs;
 public CampusController(Documents docs){this.docs=docs;}
 private String collection(String resource){return switch(resource){case "events","clubs","notices","assignments"->resource;default->throw new ResponseStatusException(HttpStatus.NOT_FOUND);};}
 @GetMapping("/{resource:events|clubs|notices|assignments}") public List<Map<String,Object>> list(@PathVariable String resource){return docs.list(collection(resource));}
 @GetMapping("/{resource:events|clubs|notices|assignments}/{id}") public Map<String,Object> get(@PathVariable String resource,@PathVariable String id){return docs.get(collection(resource),id);}
 @PostMapping("/{resource:events|clubs|notices|assignments}") @PreAuthorize("hasAnyRole('faculty','admin','superadmin')") public Map<String,Object> create(@PathVariable String resource,@RequestBody Map<String,Object> input,@AuthenticationPrincipal Identity user){
  if(!resource.equals("assignments")&&user.role().equals("faculty"))throw new ResponseStatusException(HttpStatus.FORBIDDEN);
  Input.text(input,resource.equals("clubs")?"name":"title",200);
  Map<String,Object> data=Input.fields(input,"name","title","description","body","venue","date","dueDate","subject","clubId","bannerUrl","category","logoUrl","expiresAt");data.put("ownerId",user.uid());
  if(resource.equals("events"))data.put("joined",List.of());if(resource.equals("clubs")){data.put("adminUid",user.uid());data.put("memberCount",0);}
  String id=docs.create(collection(resource),data);return docs.get(collection(resource),id);
 }
 @PatchMapping("/{resource:events|clubs|notices|assignments}/{id}") @PreAuthorize("hasAnyRole('admin','superadmin')") public Map<String,Object> update(@PathVariable String resource,@PathVariable String id,@RequestBody Map<String,Object> input){docs.update(collection(resource),id,Input.fields(input,"name","title","description","body","venue","date","dueDate","subject","bannerUrl","category","logoUrl","expiresAt"));return docs.get(collection(resource),id);}
 @DeleteMapping("/{resource:events|clubs|notices|assignments}/{id}") @PreAuthorize("hasAnyRole('admin','superadmin')") public Map<String,Object> delete(@PathVariable String resource,@PathVariable String id){Documents.validId(id);Documents.await(docs.db.collection(collection(resource)).document(id).delete());return Map.of("deleted",true);}
 @PostMapping("/events/{id}/join") public Map<String,Object> joinEvent(@PathVariable String id,@AuthenticationPrincipal Identity user){docs.get("events",id);docs.update("events",id,Map.of("joined",FieldValue.arrayUnion(user.uid())));return docs.get("events",id);}
 @PostMapping("/clubs/{id}/join") public Map<String,Object> joinClub(@PathVariable String id,@AuthenticationPrincipal Identity user){docs.get("clubs",id);String key=id+"_"+user.uid();var ref=docs.db.collection("memberships").document(key);Documents.await(docs.db.runTransaction(t->{var old=t.get(ref).get();if(!old.exists())t.create(ref,Map.of("clubId",id,"userId",user.uid(),"role","member","status","PENDING","joinedAt",com.google.cloud.Timestamp.now()));return null;}));return docs.get("memberships",key);}
 @GetMapping("/clubs/{id}/memberships") public List<Map<String,Object>> memberships(@PathVariable String id,@AuthenticationPrincipal Identity user){clubAdmin(id,user);return docs.list("memberships").stream().filter(x->id.equals(x.get("clubId"))).toList();}
 private void clubAdmin(String id,Identity user){if(!Set.of("admin","superadmin").contains(user.role())&&!user.uid().equals(docs.get("clubs",id).get("adminUid")))throw new ResponseStatusException(HttpStatus.FORBIDDEN);}
 @PostMapping("/clubs/{id}/memberships/{membershipId}/approve") public Map<String,Object> approve(@PathVariable String id,@PathVariable String membershipId,@AuthenticationPrincipal Identity user){clubAdmin(id,user);Documents.validId(membershipId);var member=docs.db.collection("memberships").document(membershipId);var club=docs.db.collection("clubs").document(id);Documents.await(docs.db.runTransaction(t->{var m=t.get(member).get();if(!id.equals(m.getString("clubId")))throw new IllegalArgumentException();if(!"APPROVED".equals(m.getString("status"))){t.update(member,"status","APPROVED");t.update(club,"memberCount",FieldValue.increment(1));}return null;}));return docs.get("memberships",membershipId);}
 @GetMapping("/clubs/{id}/{kind:gallery|posts}") public List<Map<String,Object>> clubContent(@PathVariable String id,@PathVariable String kind){return docs.list("club_"+kind).stream().filter(x->id.equals(x.get("clubId"))).toList();}
 @PostMapping("/clubs/{id}/{kind:gallery|posts}") public Map<String,Object> addContent(@PathVariable String id,@PathVariable String kind,@RequestBody Map<String,Object> input,@AuthenticationPrincipal Identity user){clubAdmin(id,user);var data=Input.fields(input,"content","images","url","thumbnailUrl","type");data.put("clubId",id);data.put("authorId",user.uid());data.put("uploaderId",user.uid());return docs.get("club_"+kind,docs.create("club_"+kind,data));}
 @GetMapping("/users") @PreAuthorize("hasAnyRole('admin','superadmin')") public List<Map<String,Object>> users(){return docs.list("users");}
 @PatchMapping("/users/{id}/role") @PreAuthorize("hasAnyRole('admin','superadmin')") public Map<String,Object> role(@PathVariable String id,@RequestBody Map<String,Object> input,@AuthenticationPrincipal Identity actor){String role=Input.text(input,"role",20);if(!Set.of("student","faculty","admin","superadmin").contains(role))throw new ResponseStatusException(HttpStatus.UNPROCESSABLE_ENTITY);var old=docs.get("users",id);if(actor.uid().equals(id)||(!actor.role().equals("superadmin")&&(!Set.of("student","faculty").contains(role)||!Set.of("student","faculty").contains(old.get("role")))))throw new ResponseStatusException(HttpStatus.FORBIDDEN);docs.update("users",id,Map.of("role",role));return docs.get("users",id);}
}
