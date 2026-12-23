package com.unisphere.controller;
import com.unisphere.repository.Documents;
import com.unisphere.security.Identity;
import com.unisphere.client.AiServiceClient;
import com.unisphere.service.Input;
import org.springframework.web.bind.annotation.*;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.web.multipart.MultipartFile;
import org.springframework.web.server.ResponseStatusException;
import org.springframework.http.*;
import java.util.*;
import java.util.concurrent.ConcurrentHashMap;
@RestController @RequestMapping("/api") public class StudyController {
 private final Documents docs;private final AiServiceClient ai;private final ConcurrentHashMap<String,long[]> limits=new ConcurrentHashMap<>();
 public StudyController(Documents d,AiServiceClient a){docs=d;ai=a;}
 private void limit(Identity u){long now=System.currentTimeMillis()/60000;long[] state=limits.compute(u.uid(),(k,v)->v==null||v[0]!=now?new long[]{now,1}:new long[]{now,v[1]+1});if(state[1]>30)throw new ResponseStatusException(HttpStatus.TOO_MANY_REQUESTS,"AI request limit exceeded");if(limits.size()>10000)limits.entrySet().removeIf(e->e.getValue()[0]!=now);}
 @PostMapping({"/summarize","/flashcards","/subject/predict"}) public Map<String,Object> tool(@RequestBody Map<String,Object> input,@AuthenticationPrincipal Identity u,jakarta.servlet.http.HttpServletRequest request){limit(u);Input.text(input,"text",100000);return ai.call(request.getRequestURI().substring(4),input);}
 @PostMapping(value="/integrity/scan",consumes=MediaType.APPLICATION_JSON_VALUE) public Map<String,Object> scan(@RequestBody Map<String,Object> input,@AuthenticationPrincipal Identity u){limit(u);String text=Input.text(input,"text",100000);return ai.call("/integrity/scan",Map.of("text",text,"ownerId",u.uid(),"references",references(u)));}
 private List<Map<String,Object>> references(Identity u){return docs.list("notes").stream().filter(n->!u.uid().equals(n.get("ownerId"))).limit(10).map(n->Map.of("id",n.get("id"),"title",n.get("title"),"ownerId",n.get("ownerId"),"text",n.getOrDefault("text",""))).toList();}
 @PostMapping(value="/integrity/scan",consumes=MediaType.MULTIPART_FORM_DATA_VALUE) public Map<String,Object> scanFile(@RequestParam MultipartFile file,@AuthenticationPrincipal Identity u)throws Exception{limit(u);if(file.isEmpty()||file.getSize()>52428800)throw new ResponseStatusException(HttpStatus.UNPROCESSABLE_ENTITY,"Invalid file size");var result=ai.extract(file.getOriginalFilename(),file.getBytes());return ai.call("/integrity/scan",Map.of("text",result.get("text"),"ownerId",u.uid(),"references",references(u)));}
 @PostMapping("/planner/build") public Map<String,Object> planner(@RequestBody Map<String,Object> input,@AuthenticationPrincipal Identity u){limit(u);var data=new HashMap<>(input);data.put("events",docs.list("events").stream().filter(e->e.get("joined") instanceof List<?> joined&&joined.contains(u.uid())).map(e->Map.of("date",String.valueOf(e.get("date")).substring(0,10))).toList());return ai.call("/planner/build",data);}
 @GetMapping("/{kind:planner|flashcards}") public List<Map<String,Object>> saved(@PathVariable String kind,@AuthenticationPrincipal Identity u){return docs.list(kind.equals("planner")?"studyPlans":"flashcards").stream().filter(d->u.uid().equals(d.get("ownerId"))).toList();}
 @PostMapping({"/planner","/flashcards/save"}) public Map<String,Object> save(@RequestBody Map<String,Object> input,@AuthenticationPrincipal Identity u,jakarta.servlet.http.HttpServletRequest r){String collection=r.getRequestURI().contains("planner")?"studyPlans":"flashcards";var data=Input.fields(input,"title","tasks","hoursPerDay","today","slots","warnings","perSubjectHours","explanation","cards","mode","source","noteId");data.put("ownerId",u.uid());return docs.get(collection,docs.create(collection,data));}
 @GetMapping("/notifications") public List<Map<String,Object>> notifications(@AuthenticationPrincipal Identity u){return docs.list("notifications").stream().filter(d->u.uid().equals(d.get("userId"))).toList();}
 @PatchMapping("/notifications/{id}") public Map<String,Object> read(@PathVariable String id,@AuthenticationPrincipal Identity u){if(!u.uid().equals(docs.get("notifications",id).get("userId")))throw new ResponseStatusException(HttpStatus.FORBIDDEN);docs.update("notifications",id,Map.of("read",true));return docs.get("notifications",id);}
 @GetMapping("/dashboard/overview") public Map<String,Object> dashboard(@AuthenticationPrincipal Identity u){return Map.of("role",u.role(),"events",docs.list("events").size(),"clubs",docs.list("clubs").size(),"notes",docs.list("notes").size(),"doubts",docs.list("doubts").size(),"notifications",notifications(u).stream().filter(n->!Boolean.TRUE.equals(n.get("read"))).count());}
}
