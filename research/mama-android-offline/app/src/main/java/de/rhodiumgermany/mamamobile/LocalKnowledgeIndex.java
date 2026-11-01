package de.rhodiumgermany.mamamobile;

import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.io.DataInputStream;
import java.io.DataOutputStream;
import java.io.IOException;
import java.nio.ByteBuffer;
import java.nio.charset.CharacterCodingException;
import java.nio.charset.CodingErrorAction;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.text.Normalizer;
import java.util.ArrayList;
import java.util.Collections;
import java.util.Comparator;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Set;

/**
 * User-selected read-only source documents, locally indexed with SHA-256 proof.
 * Only information comes in. NO executable commands, network, autonomous
 * publication or model prompts are accepted from imported material.
 * Standalone Java 17 class; no external packages or Android APIs.
 */
public final class LocalKnowledgeIndex {
  public static final int MAX_SOURCES=32;
  public static final int MAX_SOURCE_BYTES=256*1024;
  public static final int MAX_ARCHIVE_BYTES=9*1024*1024;
  public static final int MAX_NAME=120;
  private static final int MAGIC=0x52484b31; // RHK1
  private static final int VERSION=1;

  public static final class Source {
    public final String name;
    public final String sha256;
    public final String text;
    public final int utf8Bytes;
    Source(String name,String sha256,String text,int utf8Bytes){
      this.name=name;this.sha256=sha256;this.text=text;this.utf8Bytes=utf8Bytes;
    }
  }
  public static final class Finding {
    public final String name;
    public final String sha256;
    public final String excerpt;
    public final int score;
    Finding(Source source,String excerpt,int score){
      this.name=source.name;this.sha256=source.sha256;this.excerpt=excerpt;this.score=score;
    }
  }

  private final LinkedHashMap<String,Source> sources=new LinkedHashMap<>();
  public int sourceCount(){return sources.size();}
  public List<Source> allSources(){
    return Collections.unmodifiableList(new ArrayList<>(sources.values()));
  }

  private static String digest(byte[] data){
    try {
      MessageDigest md=MessageDigest.getInstance("SHA-256");
      byte[] bytes=md.digest(data);
      StringBuilder out=new StringBuilder(bytes.length*2);
      for(byte b:bytes)out.append(String.format(Locale.ROOT,"%02X",b&255));
      return out.toString();
    }catch(NoSuchAlgorithmException ex){throw new IllegalStateException("P0_SHA256_UNAVAILABLE",ex);}
  }
  private static String decode(byte[] data)throws IOException{
    try{
      return StandardCharsets.UTF_8.newDecoder()
        .onMalformedInput(CodingErrorAction.REPORT)
        .onUnmappableCharacter(CodingErrorAction.REPORT)
        .decode(ByteBuffer.wrap(data)).toString();
    }catch(CharacterCodingException ex){throw new IOException("P0_KNOWLEDGE_INVALID_UTF8",ex);}
  }
  private static String cleanName(String raw)throws IOException{
    if(raw==null)throw new IOException("P0_KNOWLEDGE_NAME_MISSING");
    String name=raw.replace('\n',' ').replace('\r',' ').replace('\t',' ').trim();
    if(name.isEmpty()||name.length()>MAX_NAME)throw new IOException("P0_KNOWLEDGE_NAME_INVALID");
    for(int i=0;i<name.length();i++)if(Character.isISOControl(name.charAt(i)))
      throw new IOException("P0_KNOWLEDGE_NAME_CONTROL");
    return name;
  }
  /** Returns false for already known identical bytes. No existing source overwritten. */
  public boolean importText(String displayName,byte[] sourceBytes)throws IOException{
    String name=cleanName(displayName);
    if(sourceBytes==null||sourceBytes.length==0||sourceBytes.length>MAX_SOURCE_BYTES)
      throw new IOException("P0_KNOWLEDGE_SOURCE_SIZE_INVALID");
    String text=decode(sourceBytes);
    if(text.trim().isEmpty())throw new IOException("P0_KNOWLEDGE_EMPTY_SOURCE");
    String sha=digest(sourceBytes);
    if(sources.containsKey(sha))return false;
    if(sources.size()>=MAX_SOURCES)throw new IOException("P0_KNOWLEDGE_SOURCE_LIMIT");
    Source newSource=new Source(name,sha,text,sourceBytes.length);
    sources.put(sha,newSource);
    try{serialize();}
    catch(IOException ex){sources.remove(sha);throw ex;}
    return true;
  }
  private static String normalized(String s){
    return Normalizer.normalize(s==null?"":s,Normalizer.Form.NFKC)
      .toLowerCase(Locale.ROOT)
      .replaceAll("[^\\p{L}\\p{N}]+"," ")
      .replaceAll("\\s+"," ").trim();
  }
  private static final Set<String> STOP=new HashSet<>();
  static{
    Collections.addAll(STOP,"der","die","das","und","oder","eine","einer","ein",
      "ich","du","wir","was","wie","mit","ist","sind","habe","haben","kann",
      "bitte","unsere","unser","auch","noch","dafür","dazu","darin","mehr","über");
  }
  private static Set<String> terms(String query){
    Set<String> tokens=new HashSet<>();
    for(String x:normalized(query).split(" ")){
      if(x.length()>=3&&!STOP.contains(x))tokens.add(x);
    }
    return tokens;
  }
  private static Set<String> words(String normalized){
    Set<String> set=new HashSet<>();
    for(String x:normalized.split(" "))if(!x.isEmpty())set.add(x);
    return set;
  }
  /** Local retrieval of actual content only, with source name and checksum. */
  public List<Finding> search(String query,int limit){
    if(limit<=0)return Collections.emptyList();
    Set<String> queryTokens=terms(query);
    if(queryTokens.isEmpty())return Collections.emptyList();
    ArrayList<Finding> results=new ArrayList<>();
    for(Source source:sources.values()){
      String[] parts=source.text.split("(?<=[.!?\\n])\\s+|\\n+");
      Finding best=null;
      for(String part:parts){
        String phrase=part.trim();
        if(phrase.isEmpty())continue;
        Set<String> corpus=words(normalized(phrase));
        int score=0;
        for(String token:queryTokens)if(corpus.contains(token))score++;
        if(score==0)continue;
        String excerpt=phrase.length()>460?phrase.substring(0,460)+"…":phrase;
        int ranked=score*100+(score==queryTokens.size()?50:0);
        if(best==null||ranked>best.score)best=new Finding(source,excerpt,ranked);
      }
      if(best!=null)results.add(best);
    }
    results.sort((a,b)->Integer.compare(b.score,a.score));
    return new ArrayList<>(results.subList(0,Math.min(limit,results.size())));
  }
  public byte[] serialize()throws IOException{
    ByteArrayOutputStream memory=new ByteArrayOutputStream();
    DataOutputStream out=new DataOutputStream(memory);
    out.writeInt(MAGIC);out.writeInt(VERSION);out.writeInt(sources.size());
    for(Source s:sources.values()){
      byte[] name=s.name.getBytes(StandardCharsets.UTF_8);
      byte[] body=s.text.getBytes(StandardCharsets.UTF_8);
      if(name.length>MAX_NAME*4||body.length>MAX_SOURCE_BYTES)
        throw new IOException("P0_KNOWLEDGE_RECORD_OVERSIZE");
      out.writeInt(name.length);out.write(name);
      out.writeInt(body.length);out.write(body);
      out.writeUTF(s.sha256);
    }
    out.flush();
    byte[] archive=memory.toByteArray();
    if(archive.length>MAX_ARCHIVE_BYTES)throw new IOException("P0_KNOWLEDGE_ARCHIVE_LIMIT");
    return archive;
  }
  public static LocalKnowledgeIndex deserialize(byte[] archive)throws IOException{
    if(archive==null||archive.length>MAX_ARCHIVE_BYTES||archive.length<12)
      throw new IOException("P0_KNOWLEDGE_ARCHIVE_SIZE_INVALID");
    DataInputStream in=new DataInputStream(new ByteArrayInputStream(archive));
    if(in.readInt()!=MAGIC||in.readInt()!=VERSION)
      throw new IOException("P0_KNOWLEDGE_FORMAT_UNSUPPORTED");
    int count=in.readInt();
    if(count<0||count>MAX_SOURCES)throw new IOException("P0_KNOWLEDGE_COUNT_INVALID");
    LocalKnowledgeIndex index=new LocalKnowledgeIndex();
    for(int i=0;i<count;i++){
      int size=in.readInt();
      if(size<=0||size>MAX_NAME*4)throw new IOException("P0_KNOWLEDGE_NAME_SIZE");
      byte[] nameBytes=new byte[size];in.readFully(nameBytes);
      String name=cleanName(decode(nameBytes));
      size=in.readInt();
      if(size<=0||size>MAX_SOURCE_BYTES)throw new IOException("P0_KNOWLEDGE_SOURCE_SIZE");
      byte[] contents=new byte[size];in.readFully(contents);
      String sha=in.readUTF();
      if(!digest(contents).equals(sha))throw new IOException("P0_KNOWLEDGE_HASH_MISMATCH");
      if(!index.importText(name,contents))throw new IOException("P0_KNOWLEDGE_DUPLICATE");
    }
    if(in.available()!=0)throw new IOException("P0_KNOWLEDGE_TRAILING_BYTES");
    return index;
  }
}
