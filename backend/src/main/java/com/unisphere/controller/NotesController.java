package com.unisphere.controller;
import com.unisphere.repository.Documents;
import com.unisphere.security.Identity;
import com.unisphere.client.AiServiceClient;
import com.unisphere.storage.FileStorage;
import com.unisphere.service.PublishGate;
import org.springframework.web.bind.annotation.*;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.web.multipart.MultipartFile;
import org.springframework.core.io.FileSystemResource;
import org.springframework.http.*;
import org.springframework.web.server.ResponseStatusException;
import java.util.*;

@RestController @RequestMapping("/api/notes")
public class NotesController {
 private final Documents docs;private final AiServiceClient ai;private final FileStorage storage;private final PublishGate gate;
 public NotesController(Documents d,AiServiceClient a,FileStorage s,PublishGate g){docs=d;ai=a;storage=s;gate=g;}
 @GetMapping public List<Map<String,Object>> list(@RequestParam(defaultValue="")String search,@RequestParam(defaultValue="")String subject,@AuthenticationPrincipal Identity user){return docs.list("notes").stream().filter(n->canRead(n,user)).filter(n->subject.isBlank()||subject.equals(n.get("subject"))).filter(n->String.valueOf(n.get("title")).toLowerCase().contains(search.toLowerCase())).map(n->{Map<String,Object> copy=new HashMap<>(n);copy.remove("text");return copy;}).toList();}
 private boolean canRead(Map<String,Object> n,Identity u){return "campus".equals(n.get("visibility"))||u.uid().equals(n.get("ownerId"))||(Set.of("admin","superadmin").contains(u.role())||("faculty".equals(u.role())&&Boolean.TRUE.equals(n.get("reviewWarning"))));}
 @PostMapping(consumes=MediaType.MULTIPART_FORM_DATA_VALUE) @PreAuthorize("hasAnyRole('faculty','admin','superadmin')") public Map<String,Object> upload(@RequestParam MultipartFile file,@RequestParam String title,@RequestParam String subject,@RequestParam(defaultValue="campus")String visibility,@RequestParam(defaultValue="")String tags,@RequestParam(defaultValue="false")boolean confirmWarning,@AuthenticationPrincipal Identity user)throws Exception{
  if(title.isBlank()||title.length()>200||subject.isBlank()||!Set.of("campus","private").contains(visibility))throw new ResponseStatusException(HttpStatus.UNPROCESSABLE_ENTITY,"Invalid note metadata");byte[] bytes=storage.bytes(file);String text=String.valueOf(ai.extract(file.getOriginalFilename(),bytes).get("text"));var refs=docs.list("notes").stream().filter(n->!user.uid().equals(n.get("ownerId"))).limit(10).map(n->Map.of("id",n.get("id"),"title",n.get("title"),"text",n.getOrDefault("text",""),"ownerId",n.get("ownerId"))).toList();var scan=ai.call("/integrity/scan",Map.of("text",text,"references",refs,"ownerId",user.uid()));boolean warning=gate.enforce(scan,confirmWarning);String path=storage.save(file.getOriginalFilename(),bytes);Map<String,Object> data=new HashMap<>();data.put("title",title);data.put("titleLower",title.toLowerCase());data.put("subject",subject);data.put("ownerId",user.uid());data.put("visibility",visibility);data.put("tags",Arrays.stream(tags.split(",")).map(String::trim).filter(s->!s.isBlank()).toList());data.put("filePath",path);data.put("text",text);data.put("verdict",scan.get("verdict"));data.put("pScore",scan.get("p_real"));data.put("score",scan.get("score"));data.put("reviewWarning",warning);try{return docs.get("notes",docs.create("notes",data));}catch(Exception e){storage.delete(path);throw e;}
 }
 @GetMapping("/{id}/preview") public Map<String,Object> preview(@PathVariable String id,@AuthenticationPrincipal Identity u){var n=docs.get("notes",id);if(!canRead(n,u))throw new ResponseStatusException(HttpStatus.FORBIDDEN);return Map.of("text",n.getOrDefault("text",""),"verdict",n.get("verdict"));}
 @GetMapping("/{id}/download") public ResponseEntity<?> download(@PathVariable String id,@AuthenticationPrincipal Identity u){var n=docs.get("notes",id);if(!canRead(n,u))throw new ResponseStatusException(HttpStatus.FORBIDDEN);var file=new FileSystemResource(storage.resolve(String.valueOf(n.get("filePath"))));return ResponseEntity.ok().header("Content-Disposition","attachment; filename=\""+file.getFilename()+"\"").contentType(MediaType.APPLICATION_OCTET_STREAM).body(file);}
}
