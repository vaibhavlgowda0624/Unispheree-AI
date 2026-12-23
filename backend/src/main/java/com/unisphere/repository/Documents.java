package com.unisphere.repository;

import com.google.cloud.firestore.*;
import org.springframework.stereotype.Repository;
import org.springframework.web.server.ResponseStatusException;
import org.springframework.http.HttpStatus;
import java.util.*;
import java.util.concurrent.*;

@Repository
public class Documents {
    public final Firestore db;
    public Documents(Firestore db) { this.db = db; }
    public static <T> T await(Future<T> f) {
        try { return f.get(15, TimeUnit.SECONDS); }
        catch (InterruptedException e) { Thread.currentThread().interrupt(); throw new ResponseStatusException(HttpStatus.SERVICE_UNAVAILABLE, "Database interrupted"); }
        catch (ExecutionException | TimeoutException e) { throw new ResponseStatusException(HttpStatus.SERVICE_UNAVAILABLE, "Database unavailable"); }
    }
    public Map<String,Object> get(String collection, String id) {
        validId(id); DocumentSnapshot s = await(db.collection(collection).document(id).get());
        if (!s.exists()) throw new ResponseStatusException(HttpStatus.NOT_FOUND, "Record not found");
        return map(s);
    }
    public List<Map<String,Object>> list(String collection) {
        return await(db.collection(collection).limit(500).get()).getDocuments().stream().map(Documents::map).toList();
    }
    public String create(String collection, Map<String,Object> data) {
        DocumentReference ref = db.collection(collection).document();
        var copy = new HashMap<>(data); copy.put("createdAt", com.google.cloud.Timestamp.now());
        await(ref.create(copy)); return ref.getId();
    }
    public void update(String collection, String id, Map<String,Object> data) {
        validId(id); await(db.collection(collection).document(id).update(data));
    }
    public static Map<String,Object> map(DocumentSnapshot s) {
        Map<String,Object> result = new HashMap<>(Objects.requireNonNull(s.getData())); result.put("id", s.getId()); return result;
    }
    public static void validId(String id) {
        if (id == null || !id.matches("[A-Za-z0-9_-]{1,128}")) throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "Invalid identifier");
    }
}
