package com.unisphere.config;
import com.fasterxml.jackson.databind.module.SimpleModule;
import com.fasterxml.jackson.databind.ser.std.StdSerializer;
import com.fasterxml.jackson.core.JsonGenerator;
import com.fasterxml.jackson.databind.SerializerProvider;
import com.google.cloud.Timestamp;
import org.springframework.context.annotation.*;
import java.io.IOException;
@Configuration public class JsonConfig {
 @Bean SimpleModule timestamps(){var module=new SimpleModule();module.addSerializer(Timestamp.class,new StdSerializer<Timestamp>(Timestamp.class){@Override public void serialize(Timestamp value,JsonGenerator generator,SerializerProvider provider)throws IOException{generator.writeString(value.toDate().toInstant().toString());}});return module;}
}
