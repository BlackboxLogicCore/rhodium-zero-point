package de.rhodiumgermany.mamamobile;

import java.io.IOException;
import java.lang.reflect.InvocationTargetException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.security.MessageDigest;
import java.util.Arrays;

/** Controlled public fixtures only. The fixed phrase is NOT an owner credential. */
public final class PortableStateArchiveSelfTest {
  private static final char[] FIXTURE="FIXTURE-ONLY-not-an-owner-key".toCharArray();
  private static Class<?> api;
  private static int passed;
  private static void ok(String name,boolean value){if(!value)throw new AssertionError(name);passed++;}
  private static Object call(String name,Class<?>[] types,Object... args)throws Exception{
    try{return api.getMethod(name,types).invoke(null,args);}
    catch(InvocationTargetException ex){throw (Exception)ex.getCause();}
  }
  private static byte[] seal(byte[] c,byte[] k,char[] p)throws Exception{
    return (byte[])call("seal",new Class<?>[]{byte[].class,byte[].class,char[].class},c,k,p);
  }
  private static Object open(byte[] a,char[] p)throws Exception{
    return call("open",new Class<?>[]{byte[].class,char[].class},a,p);
  }
  private static byte[] part(Object r,String name)throws Exception{return (byte[])r.getClass().getMethod(name).invoke(r);}
  private interface Action{void run()throws Exception;}
  private static void rejects(String name,Action action)throws Exception{
    boolean rejected=false;try{action.run();}catch(IOException expected){rejected=true;}ok(name,rejected);
  }
  private static String sha(byte[] b)throws Exception{
    StringBuilder s=new StringBuilder();for(byte x:MessageDigest.getInstance("SHA-256").digest(b))s.append(String.format("%02x",x&255));return s.toString();
  }
  public static void main(String[] args)throws Exception{
    try{api=Class.forName("de.rhodiumgermany.mamamobile.PortableStateArchive");}
    catch(ClassNotFoundException ex){throw new AssertionError("portable state archive is not implemented");}
    if(args.length==3&&args[0].equals("restore")){
      Path input=Path.of(args[1]),out=Path.of(args[2]);Files.createDirectory(out);
      Object restored=open(Files.readAllBytes(input.resolve("state.rhsa")),FIXTURE);
      byte[] c=part(restored,"chatBytes"),k=part(restored,"knowledgeBytes");
      Files.write(out.resolve("chat.bin"),c,StandardOpenOption.CREATE_NEW);
      Files.write(out.resolve("knowledge.bin"),k,StandardOpenOption.CREATE_NEW);
      System.out.println("PASS_CONTROLLED_RESTORE chat_sha256="+sha(c)+" knowledge_sha256="+sha(k));return;
    }
    ChatMemoryIndex chat=new ChatMemoryIndex();String thread=chat.createThread().id;
    chat.append(thread,"user","Kontrollierte Sicherung: Grüße, UTF-8, Matrix 𐀀.");
    chat.append(thread,"mama","Dieser Text ist eine Testfixture, kein Sprachmodell.");
    LocalKnowledgeIndex knowledge=new LocalKnowledgeIndex();
    knowledge.importText("Testquelle","Exakte Bytes: ä\nzweite Zeile\n".getBytes(StandardCharsets.UTF_8));
    byte[] c=chat.serialize(),k=knowledge.serialize(),beforeC=c.clone(),beforeK=k.clone();
    char[] originalPassword=FIXTURE.clone();byte[] a=seal(c,k,FIXTURE),saved=a.clone();
    Object first=open(a,FIXTURE),second=open(a,FIXTURE);
    ok("chat_bytes_exact_first",Arrays.equals(c,part(first,"chatBytes")));
    ok("knowledge_bytes_exact_first",Arrays.equals(k,part(first,"knowledgeBytes")));
    ok("chat_bytes_exact_second",Arrays.equals(c,part(second,"chatBytes")));
    ok("knowledge_bytes_exact_second",Arrays.equals(k,part(second,"knowledgeBytes")));
    ok("source_inputs_unchanged",Arrays.equals(c,beforeC)&&Arrays.equals(k,beforeK));
    ok("password_input_unchanged",Arrays.equals(FIXTURE,originalPassword));
    ok("archive_input_unchanged",Arrays.equals(a,saved));
    byte[] exposed=part(first,"chatBytes");exposed[0]^=1;
    ok("restored_bytes_defensive_copy",Arrays.equals(c,part(first,"chatBytes")));
    ok("fresh_encryption_changes_ciphertext",!Arrays.equals(a,seal(c,k,FIXTURE)));
    rejects("wrong_phrase_rejected",()->open(a,"WRONG-PUBLIC-FIXTURE-PHRASE".toCharArray()));
    byte[] damaged=a.clone();damaged[damaged.length-1]^=1;
    rejects("ciphertext_tampering_rejected",()->open(damaged,FIXTURE));
    byte[] header=a.clone();header[14]^=1;
    rejects("header_salt_tampering_rejected",()->open(header,FIXTURE));
    rejects("truncated_archive_rejected",()->open(Arrays.copyOf(a,a.length-1),FIXTURE));
    rejects("trailing_archive_rejected",()->open(Arrays.copyOf(a,a.length+1),FIXTURE));
    rejects("short_phrase_rejected",()->seal(c,k,"short".toCharArray()));
    rejects("malformed_chat_rejected_before_encryption",()->seal(new byte[]{1,2,3},k,FIXTURE));
    rejects("malformed_knowledge_rejected_before_encryption",()->seal(c,new byte[]{1,2,3},FIXTURE));
    if(args.length==2&&args[0].equals("write")){
      Path out=Path.of(args[1]);Files.createDirectory(out);
      Files.write(out.resolve("chat.bin"),c,StandardOpenOption.CREATE_NEW);
      Files.write(out.resolve("knowledge.bin"),k,StandardOpenOption.CREATE_NEW);
      Files.write(out.resolve("state.rhsa"),a,StandardOpenOption.CREATE_NEW);
    }
    System.out.println("PASS "+passed+"/"+passed+" CONTROLLED_FIXTURES_ONLY");
  }
}
