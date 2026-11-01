package de.rhodiumgermany.mamamobile;

import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.io.DataInputStream;
import java.io.DataOutputStream;
import java.io.IOException;
import java.text.Normalizer;
import java.util.ArrayList;
import java.util.Collections;
import java.util.Comparator;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Set;
import java.util.UUID;

/**
 * A local, content-faithful conversation ledger and cross-thread search index.
 *
 * Not a language model, not a remote ChatGPT conversation import, and not a
 * source of invented prior facts. Persist ONLY through SecureChatStore, which
 * encrypts the entire serialization with a non-exportable Android Keystore key.
 * No third-party packages and no Internet access.
 */
public final class ChatMemoryIndex {
  private static final int MAGIC=0x52484d32; // RHM2
  public static final int MAX_THREADS=200;
  public static final int MAX_MESSAGES=20000;
  public static final int MAX_BODY_LENGTH=8000;
  public static final int MAX_SERIALIZED_BYTES=10*1024*1024;
  private static final Set<String> STOP=new HashSet<>();
  static {
    Collections.addAll(STOP,"ich","du","wir","und","der","die","das","ein","eine",
      "den","dem","des","mir","dir","mit","von","aus","was","wie","wo","wer",
      "ist","sind","haben","hatten","wurde","wird","noch","auch","schon","uns",
      "über","uber","unser","unsere","unserem","unseren","damals","vorhin",
      "früher","fruher","gestern","heute","mal","bitte","dich","mich","kann",
      "kannst","erinnerst","erinnere","erinnern","chat","chats","gesagt",
      "gesprochen","besprochen","gespraech","gespräch","letzten","letztes",
      "letzter","andere","anderen","meine","deine","darin","darüber","dazu",
      "damit","davon","einmal","nochmal","etwas","denn","eigentlich");
  }

  public static final class Message {
    public final String id;
    public final String role;
    public final String body;
    public final long utcMillis;
    Message(String id,String role,String body,long utcMillis) {
      this.id=id;this.role=role;this.body=body;this.utcMillis=utcMillis;
    }
  }

  public static final class Conversation {
    public final String id;
    public String title;
    public final long createdUtcMillis;
    public long updatedUtcMillis;
    public final List<Message> messages=new ArrayList<>();
    Conversation(String id,String title,long utcMillis) {
      this.id=id;this.title=title;this.createdUtcMillis=utcMillis;
      this.updatedUtcMillis=utcMillis;
    }
  }

  public static final class Hit {
    public final String conversationId;
    public final String conversationTitle;
    public final Message message;
    public final int score;
    Hit(Conversation c,Message m,int score){
      conversationId=c.id;conversationTitle=c.title;message=m;this.score=score;
    }
  }

  private final LinkedHashMap<String,Conversation> threads=new LinkedHashMap<>();
  private int messageCount=0;

  public int threadCount(){return threads.size();}
  public int messageCount(){return messageCount;}
  public Conversation get(String id){return threads.get(id);}
  public Conversation latest(){
    Conversation last=null;
    for(Conversation c:threads.values())if(last==null||last.updatedUtcMillis<=c.updatedUtcMillis)last=c;
    return last;
  }
  public List<Conversation> recentThreads(){
    List<Conversation> r=new ArrayList<>(threads.values());
    r.sort((a,b)->Long.compare(b.updatedUtcMillis,a.updatedUtcMillis));
    return r;
  }
  public Conversation createThread(){
    if(threads.size()>=MAX_THREADS)throw new IllegalStateException("P0_MEMORY_THREAD_LIMIT");
    long now=System.currentTimeMillis();
    Conversation c=new Conversation(UUID.randomUUID().toString(),"Neues Gespräch",now);
    threads.put(c.id,c);
    return c;
  }
  public Message append(String threadId,String role,String body){
    Conversation c=threads.get(threadId);
    if(c==null)throw new IllegalStateException("P0_UNKNOWN_CONVERSATION");
    if(!"user".equals(role)&&!"mama".equals(role))throw new IllegalArgumentException("P0_INVALID_ROLE");
    if(body==null||body.trim().isEmpty())throw new IllegalArgumentException("P0_EMPTY_MESSAGE");
    if(body.length()>MAX_BODY_LENGTH)throw new IllegalArgumentException("P0_MESSAGE_TOO_LONG");
    if(messageCount>=MAX_MESSAGES)throw new IllegalStateException("P0_MEMORY_MESSAGE_LIMIT");
    long now=System.currentTimeMillis();
    Message m=new Message(UUID.randomUUID().toString(),role,body,now);
    c.messages.add(m);
    messageCount++;
    if("user".equals(role)&&"Neues Gespräch".equals(c.title)){
      c.title=makeTitle(body);
    }
    c.updatedUtcMillis=now;
    return m;
  }
  static String makeTitle(String s){
    String t=s.trim().replaceAll("\\s+"," ");
    return t.length()>52?t.substring(0,52)+"…":t;
  }
  private static String norm(String s){
    String n=Normalizer.normalize(s==null?"":s,Normalizer.Form.NFKC).toLowerCase(Locale.ROOT);
    return n.replaceAll("[^\\p{L}\\p{N}=]+"," ").replaceAll("\\s+"," ").trim();
  }
  private static Set<String> keywords(String s){
    Set<String> set=new HashSet<>();
    for(String w:norm(s).split(" ")){
      if(w.length()>=3&&!STOP.contains(w))set.add(w);
    }
    return set;
  }
  public static boolean looksLikeRecall(String question){
    String s=norm(question);
    return s.contains("erinner")||s.contains("fruher")||s.contains("früher")
      ||s.contains("fruheren")||s.contains("gesprochen")||s.contains("besprochen")
      ||s.contains("chatverlauf")||s.contains("andere chats")
      ||s.contains("was hatten wir")||s.contains("was haben wir")
      ||s.contains("letztes mal")||s.contains("was weißt du noch")
      ||s.contains("weißt du noch")||s.contains("weiss du noch");
  }
  /**
   * Fully local, deterministic keyword retrieval. Returns verbatim previous
   * messages; never fabricates missing conversations. Caller must exclude
   * the current user question to prevent self-matching.
   */
  public List<Hit> find(String question,int limit,String excludedMessageId){
    if(limit<=0)return Collections.emptyList();
    Set<String> terms=keywords(question);
    if(terms.isEmpty())return Collections.emptyList();
    List<Hit> matches=new ArrayList<>();
    for(Conversation c:threads.values()){
      for(Message m:c.messages){
        if(m.id.equals(excludedMessageId))continue;
        String normalized=norm(m.body);
        int hits=0;
        for(String w:terms)if(normalized.contains(w))hits++;
        if(hits<=0)continue;
        // Coverage takes precedence over recency. User-authored statements
        // are preferred to potentially generic assistant replies.
        int score=hits*100+(hits==terms.size()?40:0)+("user".equals(m.role)?10:0);
        matches.add(new Hit(c,m,score));
      }
    }
    matches.sort((a,b)->{
      int compare=Integer.compare(b.score,a.score);
      if(compare!=0)return compare;
      return Long.compare(b.message.utcMillis,a.message.utcMillis);
    });
    return new ArrayList<>(matches.subList(0,Math.min(limit,matches.size())));
  }
  public byte[] serialize()throws IOException{
    ByteArrayOutputStream buffer=new ByteArrayOutputStream();
    DataOutputStream out=new DataOutputStream(buffer);
    out.writeInt(MAGIC);out.writeInt(threads.size());
    for(Conversation c:threads.values()){
      out.writeUTF(c.id);out.writeUTF(c.title);
      out.writeLong(c.createdUtcMillis);out.writeLong(c.updatedUtcMillis);
      out.writeInt(c.messages.size());
      for(Message m:c.messages){
        out.writeUTF(m.id);out.writeUTF(m.role);
        out.writeLong(m.utcMillis);out.writeUTF(m.body);
      }
    }
    out.flush();
    byte[] data=buffer.toByteArray();
    if(data.length>MAX_SERIALIZED_BYTES)throw new IOException("P0_MEMORY_CAPACITY_REACHED");
    return data;
  }
  public static ChatMemoryIndex deserialize(byte[] contents)throws IOException{
    if(contents==null||contents.length>MAX_SERIALIZED_BYTES)throw new IOException("P0_MEMORY_SIZE_INVALID");
    DataInputStream in=new DataInputStream(new ByteArrayInputStream(contents));
    if(in.readInt()!=MAGIC)throw new IOException("P0_MEMORY_FORMAT_MISMATCH");
    int threads=in.readInt();
    if(threads<0||threads>MAX_THREADS)throw new IOException("P0_MEMORY_THREAD_COUNT_INVALID");
    ChatMemoryIndex index=new ChatMemoryIndex();
    for(int i=0;i<threads;i++){
      String id=in.readUTF(),title=in.readUTF();
      long created=in.readLong(),updated=in.readLong();
      int count=in.readInt();
      if(id.isEmpty()||title.isEmpty()||count<0||count>MAX_MESSAGES-index.messageCount)
        throw new IOException("P0_MEMORY_RECORD_INVALID");
      Conversation c=new Conversation(id,title,created);c.updatedUtcMillis=updated;
      if(index.threads.put(id,c)!=null)throw new IOException("P0_MEMORY_DUPLICATE_THREAD_ID");
      for(int n=0;n<count;n++){
        String mid=in.readUTF(),role=in.readUTF();
        long at=in.readLong();String body=in.readUTF();
        if(mid.isEmpty()||(!role.equals("user")&&!role.equals("mama"))
            ||body.isEmpty()||body.length()>MAX_BODY_LENGTH)
          throw new IOException("P0_MEMORY_MESSAGE_INVALID");
        c.messages.add(new Message(mid,role,body,at));index.messageCount++;
      }
    }
    if(in.available()!=0)throw new IOException("P0_MEMORY_TRAILING_DATA");
    return index;
  }
}
