package com.unisphere.config;

import com.google.auth.oauth2.GoogleCredentials;
import com.google.auth.oauth2.AccessToken;
import com.google.cloud.firestore.Firestore;
import com.google.firebase.FirebaseApp;
import com.google.firebase.FirebaseOptions;
import com.google.firebase.cloud.FirestoreClient;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import java.io.IOException;

@Configuration
public class FirebaseConfig {
    @Bean public FirebaseApp firebaseApp(@Value("${unisphere.firebase-project-id}") String project) throws IOException {
        boolean emulator = System.getenv("FIREBASE_AUTH_EMULATOR_HOST") != null;
        if (emulator != (System.getenv("FIRESTORE_EMULATOR_HOST") != null)) throw new IllegalStateException("Set both Firebase emulator hosts or neither");
        GoogleCredentials credentials = emulator ? GoogleCredentials.create(new AccessToken("owner", null)) : GoogleCredentials.getApplicationDefault();
        return FirebaseApp.initializeApp(FirebaseOptions.builder().setProjectId(project).setCredentials(credentials).build());
    }
    @Bean public Firestore firestore(FirebaseApp app) { return FirestoreClient.getFirestore(app); }
}
