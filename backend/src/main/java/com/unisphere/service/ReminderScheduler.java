package com.unisphere.service;
import com.unisphere.repository.Documents;
import org.springframework.stereotype.Service;
import org.springframework.scheduling.annotation.Scheduled;
import java.time.*;
import java.util.*;
@Service public class ReminderScheduler {
 private final Documents docs;private final Notifications notifications;
 public ReminderScheduler(Documents d,Notifications n){docs=d;notifications=n;}
 @Scheduled(fixedDelayString="${unisphere.reminder-interval-ms}") public void dispatch(){
  try{LocalDate today=LocalDate.now(ZoneId.of("Asia/Kolkata"));
   for(var plan:docs.list("studyPlans")){Object raw=plan.get("slots");if(!(raw instanceof List<?> slots))continue;
    for(int i=0;i<slots.size();i++){if(!(slots.get(i) instanceof Map<?,?> slot))continue;if(!today.toString().equals(String.valueOf(slot.get("date"))))continue;
     String key="plan_"+plan.get("id")+"_"+i;sendOnce(key,String.valueOf(plan.get("ownerId")),"Study reminder",String.valueOf(slot.get("title")));}}
   for(var event:docs.list("events")){String date=String.valueOf(event.get("date"));if(date.length()<10||!today.toString().equals(date.substring(0,10)))continue;
    if(event.get("joined") instanceof List<?> users)for(Object uid:users)sendOnce("event_"+event.get("id")+"_"+uid,String.valueOf(uid),"Event reminder",String.valueOf(event.get("title")));}
  }catch(Exception e){System.getLogger(getClass().getName()).log(System.Logger.Level.WARNING,"Reminder dispatch will retry");}
 }
 private void sendOnce(String key,String uid,String title,String body){var ref=docs.db.collection("reminderDeliveries").document(key);boolean claimed=Documents.await(docs.db.runTransaction(t->{var current=t.get(ref).get();if(current.exists())return false;t.create(ref,Map.of("createdAt",com.google.cloud.Timestamp.now(),"userId",uid));return true;}));if(claimed){try{notifications.send(uid,title,body,"reminders");}catch(Exception e){Documents.await(ref.delete());throw e;}}}
}
