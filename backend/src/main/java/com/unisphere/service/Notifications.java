package com.unisphere.service;
import com.unisphere.repository.Documents;
import com.google.firebase.FirebaseApp;
import com.google.firebase.messaging.*;
import org.springframework.stereotype.Service;
import org.springframework.beans.factory.annotation.Value;
import java.util.*;
@Service public class Notifications {
 private final Documents docs;private final FirebaseApp app;private final boolean enabled;
 public Notifications(Documents d,FirebaseApp a,@Value("${unisphere.fcm-enabled}")boolean enabled){docs=d;app=a;this.enabled=enabled;}
 public void send(String uid,String title,String body,String type){var user=docs.get("users",uid);Object preferences=user.get("notificationSettings");if(preferences instanceof Map<?,?> p&&Boolean.FALSE.equals(p.get(type)))return;String id=docs.create("notifications",Map.of("userId",uid,"title",title,"body",body,"type",type,"read",false,"deliveryStatus","PENDING"));String token=Objects.toString(user.get("fcmToken"),"");String status="SKIPPED";if(enabled&&!token.isBlank()){try{FirebaseMessaging.getInstance(app).send(Message.builder().setToken(token).setNotification(Notification.builder().setTitle(title).setBody(body).build()).build());status="SENT";}catch(FirebaseMessagingException e){status="FAILED";}}docs.update("notifications",id,Map.of("deliveryStatus",status));}
}
