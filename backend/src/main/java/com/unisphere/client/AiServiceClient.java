package com.unisphere.client;
import org.springframework.stereotype.Component;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.web.client.RestClient;
import org.springframework.http.client.SimpleClientHttpRequestFactory;
import org.springframework.web.server.ResponseStatusException;
import org.springframework.http.*;
import org.springframework.util.LinkedMultiValueMap;
import org.springframework.core.io.ByteArrayResource;
import java.util.*;

@Component
public class AiServiceClient {
 private final RestClient http;
 public AiServiceClient(@Value("${unisphere.ai-service-url}")String url){var factory=new SimpleClientHttpRequestFactory();factory.setConnectTimeout(3000);factory.setReadTimeout(60000);http=RestClient.builder().baseUrl(url).requestFactory(factory).build();}
 @SuppressWarnings("unchecked") public Map<String,Object> call(String path,Object payload){try{return http.post().uri(path).body(payload).retrieve().body(Map.class);}catch(org.springframework.web.client.HttpClientErrorException e){throw new ResponseStatusException(HttpStatus.UNPROCESSABLE_ENTITY,"AI service rejected the input");}catch(Exception e){throw new ResponseStatusException(HttpStatus.SERVICE_UNAVAILABLE,"AI service unavailable; please retry");}}
 @SuppressWarnings("unchecked") public Map<String,Object> extract(String filename,byte[] bytes){var parts=new LinkedMultiValueMap<String,Object>();parts.add("file",new ByteArrayResource(bytes){public String getFilename(){return filename;}});try{return http.post().uri("/extract").contentType(MediaType.MULTIPART_FORM_DATA).body(parts).retrieve().body(Map.class);}catch(org.springframework.web.client.HttpClientErrorException e){throw new ResponseStatusException(HttpStatus.UNPROCESSABLE_ENTITY,"File is empty, unreadable or unsupported");}catch(Exception e){throw new ResponseStatusException(HttpStatus.SERVICE_UNAVAILABLE,"AI extraction unavailable");}}
}
