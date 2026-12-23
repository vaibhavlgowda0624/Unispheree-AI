package com.unisphere.service;
import java.util.*;
import org.springframework.stereotype.Service;
import org.springframework.web.server.ResponseStatusException;
import org.springframework.http.HttpStatus;
@Service public class PublishGate {
 public boolean enforce(Map<String,Object> scan,boolean confirm){String verdict=Objects.toString(scan.get("verdict"),"");if(verdict.equals("FAKE"))throw new ResponseStatusException(HttpStatus.UNPROCESSABLE_ENTITY,"FAKE notes cannot be published: "+scan.getOrDefault("flags",List.of()));if(verdict.equals("SUSPICIOUS")){if(!confirm)throw new ResponseStatusException(HttpStatus.CONFLICT,"SUSPICIOUS notes require confirmWarning=true");return true;}if(!verdict.equals("REAL"))throw new ResponseStatusException(HttpStatus.SERVICE_UNAVAILABLE,"Invalid integrity verdict");return false;}
}
