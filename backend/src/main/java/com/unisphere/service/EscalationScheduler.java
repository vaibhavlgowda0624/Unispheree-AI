package com.unisphere.service;
import com.unisphere.repository.Documents;
import com.google.cloud.Timestamp;
import org.springframework.stereotype.Service;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.beans.factory.annotation.Value;
import java.time.Instant;
import java.util.*;
@Service public class EscalationScheduler {
 private final Documents docs;private final Notifications notifications;private final double hours;
 public EscalationScheduler(Documents d,Notifications n,@Value("${unisphere.t-wait}")double h){docs=d;notifications=n;hours=h;}
 public static boolean eligible(Map<String,Object> d,Instant now,double hours){Object created=d.get("createdAt");return "OPEN".equals(d.get("status"))&&((Number)d.getOrDefault("answerCount",0)).intValue()==0&&created instanceof Timestamp t&&t.toDate().toInstant().isBefore(now.minusMillis((long)(hours*3600000)));}
 @Scheduled(fixedDelayString="${unisphere.escalation-interval-ms}") public void run(){try{for(var d:docs.list("doubts")){if(!eligible(d,Instant.now(),hours))continue;var ref=docs.db.collection("doubts").document(String.valueOf(d.get("id")));boolean changed=Documents.await(docs.db.runTransaction(t->{var current=t.get(ref).get();if(!eligible(current.getData(),Instant.now(),hours))return false;t.update(ref,Map.of("status","ESCALATED","escalatedAt",Timestamp.now()));return true;}));if(changed)for(var faculty:docs.list("users")){if("faculty".equals(faculty.get("role"))&&faculty.getOrDefault("subjects",List.of()) instanceof List<?> subjects&&subjects.contains(d.get("subject")))notifications.send(String.valueOf(faculty.get("id")),"Unanswered doubt escalated","A doubt in your subject needs attention","doubts");}}}catch(Exception e){System.getLogger(getClass().getName()).log(System.Logger.Level.WARNING,"Escalation cycle unavailable; retrying next interval");}}
}
