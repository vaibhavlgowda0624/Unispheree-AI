package com.unisphere;
import com.unisphere.service.PublishGate;
import com.unisphere.service.EscalationScheduler;
import com.unisphere.storage.FileStorage;
import com.google.cloud.Timestamp;
import org.junit.jupiter.api.Test;
import org.springframework.web.server.ResponseStatusException;
import java.time.Instant;
import java.util.Map;
import static org.junit.jupiter.api.Assertions.*;
class PolicyTests {
 @Test void fakeNeverPublishes(){assertThrows(ResponseStatusException.class,()->new PublishGate().enforce(Map.of("verdict","FAKE"),true));}
 @Test void suspiciousNeedsConfirmation(){var gate=new PublishGate();assertThrows(ResponseStatusException.class,()->gate.enforce(Map.of("verdict","SUSPICIOUS"),false));assertTrue(gate.enforce(Map.of("verdict","SUSPICIOUS"),true));}
 @Test void realPasses(){assertFalse(new PublishGate().enforce(Map.of("verdict","REAL"),false));}
 @Test void missingVerdictFailsClosed(){assertThrows(ResponseStatusException.class,()->new PublishGate().enforce(Map.of(),true));}
 @Test void contentSniffRejectsSpoofedDocuments(){assertThrows(ResponseStatusException.class,()->FileStorage.sniff("pdf","not a PDF".getBytes()));assertThrows(ResponseStatusException.class,()->FileStorage.sniff("docx","not a ZIP".getBytes()));}
 @Test void contentSniffAcceptsActualPlainText(){assertDoesNotThrow(()->FileStorage.sniff("txt","DBMS notes on normalization".getBytes(java.nio.charset.StandardCharsets.UTF_8)));}
 @Test void onlyOldUnansweredOpenDoubtsEscalate(){var now=Instant.now();var old=Timestamp.ofTimeSecondsAndNanos(now.minusSeconds(7200).getEpochSecond(),0);assertTrue(EscalationScheduler.eligible(Map.of("status","OPEN","answerCount",0,"createdAt",old),now,1));assertFalse(EscalationScheduler.eligible(Map.of("status","ANSWERED","answerCount",1,"createdAt",old),now,1));assertFalse(EscalationScheduler.eligible(Map.of("status","ESCALATED","answerCount",0,"createdAt",old),now,1));}
}
