package com.unisphere.controller;
import com.unisphere.storage.FileStorage;
import com.unisphere.repository.Documents;
import com.unisphere.security.Identity;
import org.springframework.web.bind.annotation.*;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.web.multipart.MultipartFile;
import org.springframework.core.io.FileSystemResource;
import org.springframework.http.*;
import org.springframework.web.server.ResponseStatusException;
import java.util.*;
import java.nio.file.Files;
@RestController @RequestMapping("/api/files") public class FilesController {
 private final FileStorage storage;private final Documents docs;
 public FilesController(FileStorage s,Documents d){storage=s;docs=d;}
 @PostMapping(consumes=MediaType.MULTIPART_FORM_DATA_VALUE) public Map<String,Object> upload(@RequestParam MultipartFile file,@AuthenticationPrincipal Identity user)throws Exception{
  String name=Objects.toString(file.getOriginalFilename(),"");String ext=name.substring(name.lastIndexOf('.')+1).toLowerCase(Locale.ROOT);
  boolean image=Set.of("jpg","jpeg","png","webp").contains(ext);
  if(!image&&!Set.of("faculty","admin","superadmin").contains(user.role()))throw new ResponseStatusException(HttpStatus.FORBIDDEN);
  byte[] data=storage.bytes(file);String path=storage.save(name,data);
  try{String id=docs.create("files",Map.of("ownerId",user.uid(),"filePath",path,"image",image));return Map.of("id",id,"url","/api/files/"+id);}catch(Exception e){storage.delete(path);throw e;}
 }
 @GetMapping("/{id}") public ResponseEntity<?> download(@PathVariable String id,@AuthenticationPrincipal Identity user)throws Exception{
  var record=docs.get("files",id);var path=storage.resolve(String.valueOf(record.get("filePath")));
  String mime=Files.probeContentType(path);return ResponseEntity.ok().header("X-Content-Type-Options","nosniff").contentType(MediaType.parseMediaType(mime==null?"application/octet-stream":mime)).body(new FileSystemResource(path));
 }
}
