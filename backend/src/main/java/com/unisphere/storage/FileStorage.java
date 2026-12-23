package com.unisphere.storage;
import org.springframework.stereotype.Service;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.web.multipart.MultipartFile;
import org.springframework.web.server.ResponseStatusException;
import org.springframework.http.HttpStatus;
import java.nio.file.*;
import java.util.*;
import java.io.*;

@Service
public class FileStorage {
 private final Path root;
 public FileStorage(@Value("${unisphere.upload-dir}")String dir)throws IOException{root=Path.of(dir).toAbsolutePath().normalize();Files.createDirectories(root);}
 public byte[] bytes(MultipartFile file)throws IOException{if(file.isEmpty()||file.getSize()>52428800)throw new ResponseStatusException(HttpStatus.UNPROCESSABLE_ENTITY,"File must contain 1 byte to 50 MB");String name=Objects.toString(file.getOriginalFilename(),"").toLowerCase(Locale.ROOT);String ext=name.substring(name.lastIndexOf('.')+1);if(!Set.of("pdf","doc","docx","txt","md","py","png","jpg","jpeg","webp").contains(ext))throw new ResponseStatusException(HttpStatus.UNPROCESSABLE_ENTITY,"Unsupported file extension");return file.getBytes();}
 public String save(String original,byte[] bytes)throws IOException{String ext=original.substring(original.lastIndexOf('.')+1).toLowerCase(Locale.ROOT);sniff(ext,bytes);String name=UUID.randomUUID()+"."+ext;Files.write(resolve(name),bytes,StandardOpenOption.CREATE_NEW);return name;}
 public static void sniff(String ext,byte[] b){boolean ok=switch(ext){
  case "pdf"->starts(b,new byte[]{37,80,68,70,45});
  case "png"->starts(b,new byte[]{(byte)137,80,78,71,13,10,26,10});
  case "jpg","jpeg"->starts(b,new byte[]{(byte)255,(byte)216,(byte)255});
  case "webp"->b.length>=12&&new String(b,0,4,java.nio.charset.StandardCharsets.US_ASCII).equals("RIFF")&&new String(b,8,4,java.nio.charset.StandardCharsets.US_ASCII).equals("WEBP");
  case "docx"->starts(b,new byte[]{80,75,3,4});
  case "doc"->starts(b,new byte[]{(byte)208,(byte)207,17,(byte)224,(byte)161,(byte)177,26,(byte)225});
  case "txt","md","py"->validText(b);
  default->false;};if(!ok)throw new ResponseStatusException(HttpStatus.UNPROCESSABLE_ENTITY,"File contents do not match supported format");}
 private static boolean starts(byte[] b,byte[] magic){if(b.length<magic.length)return false;for(int i=0;i<magic.length;i++)if(b[i]!=magic[i])return false;return true;}
 private static boolean validText(byte[] b){try{String text=java.nio.charset.StandardCharsets.UTF_8.newDecoder().decode(java.nio.ByteBuffer.wrap(b)).toString();return text.chars().noneMatch(c->c==0);}catch(java.nio.charset.CharacterCodingException e){return false;}}
 public Path resolve(String name){if(name==null||!name.matches("[A-Za-z0-9-]+\\.[A-Za-z0-9]+"))throw new ResponseStatusException(HttpStatus.BAD_REQUEST,"Invalid file identifier");Path p=root.resolve(name).normalize();if(!p.startsWith(root))throw new ResponseStatusException(HttpStatus.BAD_REQUEST);return p;}
 public void delete(String name)throws IOException{Files.deleteIfExists(resolve(name));}
}
