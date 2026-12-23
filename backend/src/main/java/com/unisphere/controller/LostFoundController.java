package com.unisphere.controller;
import com.unisphere.repository.Documents;
import com.unisphere.security.Identity;
import com.unisphere.client.AiServiceClient;
import com.unisphere.service.Input;
import org.springframework.web.bind.annotation.*;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.web.server.ResponseStatusException;
import org.springframework.http.HttpStatus;
import java.util.*;
@RestController @RequestMapping("/api/lostfound") public class LostFoundController {
 private final Documents docs;private final AiServiceClient ai;
 public LostFoundController(Documents d,AiServiceClient a){docs=d;ai=a;}
 private String collection(String type){return switch(type){case "lost"->"lost_items";case "found"->"found_items";default->throw new ResponseStatusException(HttpStatus.UNPROCESSABLE_ENTITY,"type must be lost or found");};}
 @GetMapping public List<Map<String,Object>> list(@RequestParam(defaultValue="lost")String type){return docs.list(collection(type));}
 @PostMapping @PreAuthorize("hasRole('student')") public Map<String,Object> create(@RequestBody Map<String,Object> input,@AuthenticationPrincipal Identity u){String type=Input.text(input,"type",10),description=Input.text(input,"description",5000);var data=Input.fields(input,"keywords","location","imageUrl");data.putAll(Map.of("type",type,"description",description,"ownerId",u.uid(),"status","open"));String id=docs.create(collection(type),data);return docs.get(collection(type),id);}
 @GetMapping("/{type}/{id}/matches") @SuppressWarnings("unchecked") public Map<String,Object> matches(@PathVariable String type,@PathVariable String id,@AuthenticationPrincipal Identity u){var item=docs.get(collection(type),id);if(!u.uid().equals(item.get("ownerId")))throw new ResponseStatusException(HttpStatus.FORBIDDEN);var others=docs.list(collection(type.equals("lost")?"found":"lost")).stream().limit(200).map(d->Map.of("id",d.get("id"),"type",d.get("type"),"description",d.get("description"),"keywords",d.getOrDefault("keywords",List.of()))).toList();var result=ai.call("/lostfound/match",Map.of("item",Map.of("type",type,"description",item.get("description"),"keywords",item.getOrDefault("keywords",List.of())),"others",others));for(var match:(List<Map<String,Object>>)result.getOrDefault("matches",List.of())){String lost=type.equals("lost")?id:String.valueOf(match.get("id")),found=type.equals("found")?id:String.valueOf(match.get("id"));Documents.await(docs.db.collection("matches").document(lost+"_"+found).set(Map.of("lostItemId",lost,"foundItemId",found,"score",match.get("score"),"status","suggested"),com.google.cloud.firestore.SetOptions.merge()));}return result;}
 @PostMapping("/{type}/{id}/claims") public Map<String,Object> claim(@PathVariable String type,@PathVariable String id,@RequestBody Map<String,Object> input,@AuthenticationPrincipal Identity u){var item=docs.get(collection(type),id);return docs.get("claims",docs.create("claims",Map.of("itemId",id,"itemType",type,"itemOwnerId",item.get("ownerId"),"claimantId",u.uid(),"message",Input.text(input,"message",2000),"status","PENDING")));}
 @GetMapping("/claims") public List<Map<String,Object>> claims(@AuthenticationPrincipal Identity u){return docs.list("claims").stream().filter(d->u.uid().equals(d.get("claimantId"))||u.uid().equals(d.get("itemOwnerId"))).toList();}
 @PostMapping("/claims/{id}/approve") public Map<String,Object> approve(@PathVariable String id,@AuthenticationPrincipal Identity u){var claim=docs.get("claims",id);if(!u.uid().equals(claim.get("itemOwnerId")))throw new ResponseStatusException(HttpStatus.FORBIDDEN);var batch=docs.db.batch();batch.update(docs.db.collection("claims").document(id),"status","APPROVED");batch.update(docs.db.collection(collection(String.valueOf(claim.get("itemType")))).document(String.valueOf(claim.get("itemId"))),"status","claimed");Documents.await(batch.commit());return docs.get("claims",id);}
}
