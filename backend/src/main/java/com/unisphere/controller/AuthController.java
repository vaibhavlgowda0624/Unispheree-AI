package com.unisphere.controller;
import com.unisphere.repository.Documents;
import com.unisphere.security.Identity;
import com.unisphere.service.Input;
import com.google.firebase.FirebaseApp;
import com.google.firebase.auth.*;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.client.RestClient;
import org.springframework.web.server.ResponseStatusException;
import org.springframework.http.HttpStatus;
import java.util.*;

@RestController @RequestMapping("/api/auth")
public class AuthController {
 private final Documents docs; private final FirebaseApp app; private final String key; private final RestClient http=RestClient.create();
 public AuthController(Documents docs,FirebaseApp app,@Value("${unisphere.firebase-web-api-key}")String key){this.docs=docs;this.app=app;this.key=key;}
 private String endpoint(String method){String host=System.getenv("FIREBASE_AUTH_EMULATOR_HOST");return (host==null?"https://identitytoolkit.googleapis.com":"http://"+host+"/identitytoolkit.googleapis.com")+"/v1/accounts:"+method+"?key="+(host==null?key:"demo-key");}
 @SuppressWarnings("unchecked") private Map<String,Object> call(String method,Map<String,Object> data){try{return http.post().uri(endpoint(method)).body(data).retrieve().body(Map.class);}catch(Exception e){throw new ResponseStatusException(HttpStatus.UNAUTHORIZED,"Authentication request failed");}}
 @PostMapping("/login") public Map<String,Object> login(@RequestBody Map<String,Object> data){String email=Input.text(data,"email",254),password=Input.text(data,"password",128);var result=call("signInWithPassword",Map.of("email",email,"password",password,"returnSecureToken",true));result.put("user",docs.get("users",String.valueOf(result.get("localId"))));return result;}
 @PostMapping("/register") public Map<String,Object> register(@RequestBody Map<String,Object> data) throws Exception {
  String name=Input.text(data,"name",100),email=Input.text(data,"email",254),password=Input.text(data,"password",128);if(password.length()<8)throw new ResponseStatusException(HttpStatus.UNPROCESSABLE_ENTITY,"Password must contain at least 8 characters");
  UserRecord user=FirebaseAuth.getInstance(app).createUser(new UserRecord.CreateRequest().setEmail(email).setPassword(password).setDisplayName(name));
  try{Documents.await(docs.db.collection("users").document(user.getUid()).create(Map.of("name",name,"email",email,"role","student","createdAt",com.google.cloud.Timestamp.now())));}catch(Exception e){FirebaseAuth.getInstance(app).deleteUser(user.getUid());throw e;}
  return login(data);
 }
 @PostMapping({"/reset","/forgot-password"}) public Map<String,Object> reset(@RequestBody Map<String,Object> data){call("sendOobCode",Map.of("requestType","PASSWORD_RESET","email",Input.text(data,"email",254)));return Map.of("message","Password reset requested");}
 @PostMapping("/refresh") @SuppressWarnings("unchecked") public Map<String,Object> refresh(@RequestBody Map<String,Object> data){String host=System.getenv("FIREBASE_AUTH_EMULATOR_HOST");String url=(host==null?"https://securetoken.googleapis.com":"http://"+host+"/securetoken.googleapis.com")+"/v1/token?key="+(host==null?key:"demo-key");var body=new org.springframework.util.LinkedMultiValueMap<String,String>();body.add("grant_type","refresh_token");body.add("refresh_token",Input.text(data,"refreshToken",10000));try{var r=http.post().uri(url).contentType(org.springframework.http.MediaType.APPLICATION_FORM_URLENCODED).body(body).retrieve().body(Map.class);return Map.of("idToken",r.get("id_token"),"refreshToken",r.get("refresh_token"));}catch(Exception e){throw new ResponseStatusException(HttpStatus.UNAUTHORIZED,"Refresh failed");}}
 @GetMapping("/profile") public Map<String,Object> profile(@AuthenticationPrincipal Identity user){return docs.get("users",user.uid());}
 @PatchMapping("/profile") public Map<String,Object> profile(@AuthenticationPrincipal Identity user,@RequestBody Map<String,Object> data){var fields=Input.fields(data,"name","phone","branch","year","fcmToken","notificationSettings");if(!fields.isEmpty())docs.update("users",user.uid(),fields);return profile(user);}
}
