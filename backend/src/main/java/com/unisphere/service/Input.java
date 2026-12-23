package com.unisphere.service;
import java.util.*;
import org.springframework.web.server.ResponseStatusException;
import org.springframework.http.HttpStatus;
public final class Input {
 private Input(){}
 public static String text(Map<String,Object> data,String key,int max){Object v=data.get(key); if(!(v instanceof String s)||s.isBlank()||s.length()>max) throw new ResponseStatusException(HttpStatus.UNPROCESSABLE_ENTITY,"Invalid "+key);return ((String)v).trim();}
 public static Map<String,Object> fields(Map<String,Object> data,String... keys){Map<String,Object> out=new HashMap<>();for(String key:keys)if(data.containsKey(key))out.put(key,data.get(key));return out;}
}
