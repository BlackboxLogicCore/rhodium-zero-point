package de.rhodiumgermany.mamamobile;

import java.io.*;
import java.nio.channels.FileChannel;
import java.nio.channels.FileLock;
import java.nio.file.*;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.Arrays;
import java.util.concurrent.ConcurrentHashMap;
import static java.nio.file.StandardOpenOption.*;
import static java.nio.file.LinkOption.NOFOLLOW_LINKS;

/** One checksummed active pair with an explicit previous pair. No network or Android UI.
 * Caller must supply an app-private directory. Files are not individually encrypted.
 * Atomic rename is REQUIRED: never falls back to non-atomic replacement.
 * Lock coordinates participating instances/processes, not arbitrary external writers.
 */
public final class AtomicUserStateRepository {
  private static final byte[] MAGIC={'R','H','P','A','I','R','0','1'};
  private static final int MAX=PortableStateArchive.MAX_PLAINTEXT+8+32;
  private static final ConcurrentHashMap<Path,Object> LOCKS=new ConcurrentHashMap<>();
  private final Path root;
  private final Object monitor;
  public AtomicUserStateRepository(Path directory)throws IOException{
    Files.createDirectories(directory);root=directory.toRealPath();
    monitor=LOCKS.computeIfAbsent(root,p->new Object());
  }
  public static final class Snapshot {
    private final byte[] chat,knowledge,encoded;
    private Snapshot(byte[] c,byte[] k,byte[] e){chat=c.clone();knowledge=k.clone();encoded=e.clone();}
    public byte[] chatBytes(){return chat.clone();}
    public byte[] knowledgeBytes(){return knowledge.clone();}
    public String digest(){return hex(hash(encoded));}
  }
  private interface Operation<T>{T run()throws IOException;}
  private <T>T locked(Operation<T> operation)throws IOException{
    synchronized(monitor){
      Path path=root.resolve("state.lock");
      if(Files.isSymbolicLink(path))throw new IOException("STATE_LOCK_SYMLINK");
      try(FileChannel channel=FileChannel.open(path,CREATE,WRITE,NOFOLLOW_LINKS);
          FileLock ignored=channel.lock()){return operation.run();}
    }
  }
  private static byte[] hash(byte[] input){
    try{return MessageDigest.getInstance("SHA-256").digest(input);}
    catch(NoSuchAlgorithmException e){throw new AssertionError(e);}
  }
  private static String hex(byte[] value){StringBuilder out=new StringBuilder();for(byte b:value)out.append(String.format("%02x",b&255));return out.toString();}
  private static Snapshot encode(byte[] chat,byte[] knowledge)throws IOException{
    if(chat==null||knowledge==null||chat.length>ChatMemoryIndex.MAX_SERIALIZED_BYTES||knowledge.length>LocalKnowledgeIndex.MAX_ARCHIVE_BYTES)
      throw new IOException("STATE_PAYLOAD_SIZE");
    byte[] c=chat.clone(),k=knowledge.clone();
    if(!Arrays.equals(c,ChatMemoryIndex.deserialize(c).serialize())||!Arrays.equals(k,LocalKnowledgeIndex.deserialize(k).serialize()))
      throw new IOException("STATE_NONCANONICAL");
    ByteArrayOutputStream buffer=new ByteArrayOutputStream();DataOutputStream out=new DataOutputStream(buffer);
    out.write(MAGIC);out.writeInt(c.length);out.write(c);out.writeInt(k.length);out.write(k);out.flush();
    byte[] body=buffer.toByteArray();out.write(hash(body));out.flush();
    return new Snapshot(c,k,buffer.toByteArray());
  }
  private static Snapshot decode(byte[] value)throws IOException{
    if(value.length<48||value.length>MAX)throw new IOException("STATE_SIZE");
    byte[] body=Arrays.copyOf(value,value.length-32);
    if(!MessageDigest.isEqual(hash(body),Arrays.copyOfRange(value,value.length-32,value.length)))throw new IOException("STATE_CHECKSUM");
    DataInputStream in=new DataInputStream(new ByteArrayInputStream(body));byte[] magic=new byte[8];in.readFully(magic);
    if(!Arrays.equals(magic,MAGIC))throw new IOException("STATE_FORMAT");
    int n=in.readInt();if(n<0||n>ChatMemoryIndex.MAX_SERIALIZED_BYTES||n>in.available()-4)throw new IOException("STATE_CHAT_SIZE");
    byte[] c=new byte[n];in.readFully(c);n=in.readInt();
    if(n<0||n>LocalKnowledgeIndex.MAX_ARCHIVE_BYTES||n!=in.available())throw new IOException("STATE_KNOWLEDGE_SIZE");
    byte[] k=new byte[n];in.readFully(k);Snapshot checked=encode(c,k);
    if(!Arrays.equals(checked.encoded,value))throw new IOException("STATE_NONCANONICAL");return checked;
  }
  private byte[] read(String name)throws IOException{
    Path path=root.resolve(name);
    if(Files.notExists(path,NOFOLLOW_LINKS))return null;
    if(!Files.isRegularFile(path,NOFOLLOW_LINKS))throw new IOException("STATE_NOT_REGULAR_FILE");
    try(InputStream in=Files.newInputStream(path,READ,NOFOLLOW_LINKS);ByteArrayOutputStream out=new ByteArrayOutputStream()){
      byte[] buffer=new byte[8192];int n;
      while((n=in.read(buffer))!=-1){if(out.size()>MAX-n)throw new IOException("STATE_SIZE");out.write(buffer,0,n);}return out.toByteArray();
    }
  }
  private Snapshot current()throws IOException{
    byte[] data=read("active-state.bin");if(data==null)throw new IOException("STATE_ABSENT_EXPLICIT_INITIALIZATION_REQUIRED");return decode(data);
  }
  private void publish(String name,byte[] data)throws IOException{
    Path target=root.resolve(name);
    if(Files.exists(target,NOFOLLOW_LINKS)&&!Files.isRegularFile(target,NOFOLLOW_LINKS))throw new IOException("STATE_NOT_REGULAR_FILE");
    Path temporary=Files.createTempFile(root,"state-pending-",".tmp");
    try{
      try(FileOutputStream out=new FileOutputStream(temporary.toFile())){out.write(data);out.getFD().sync();}
      Files.move(temporary,target,StandardCopyOption.ATOMIC_MOVE,StandardCopyOption.REPLACE_EXISTING);
    }finally{Files.deleteIfExists(temporary);}
  }
  private Snapshot replaceLocked(String expected,Snapshot next)throws IOException{
    Snapshot old=current();if(expected==null||!old.digest().equals(expected))throw new IOException("STATE_STALE_WRITER");
    // Previous pair must be committed before replacing the active pair.
    publish("previous-state.bin",old.encoded);publish("active-state.bin",next.encoded);return next;
  }
  public Snapshot load()throws IOException{return locked(()->current());}
  /** Explicit migration only. Existing legacy files are never read/modified by this class. */
  public Snapshot initialize(byte[] chat,byte[] knowledge)throws IOException{
    Snapshot initial=encode(chat,knowledge);
    return locked(()->{
      if(read("active-state.bin")!=null||read("previous-state.bin")!=null)throw new IOException("STATE_ALREADY_PRESENT");
      publish("previous-state.bin",initial.encoded);publish("active-state.bin",initial.encoded);return initial;
    });
  }
  public Snapshot replace(String expected,byte[] chat,byte[] knowledge)throws IOException{
    Snapshot next=encode(chat,knowledge);return locked(()->replaceLocked(expected,next));
  }
  public Snapshot rollback(String expected)throws IOException{
    return locked(()->{byte[] prior=read("previous-state.bin");if(prior==null)throw new IOException("STATE_PREVIOUS_ABSENT");return replaceLocked(expected,decode(prior));});
  }
  public String missingRecoveryDigest()throws IOException{
    return locked(()->{
      if(read("active-state.bin")!=null)throw new IOException("STATE_ACTIVE_PRESENT");
      byte[] prior=read("previous-state.bin");
      if(prior==null)throw new IOException("STATE_PREVIOUS_ABSENT");
      return decode(prior).digest();
    });
  }
  /** Explicit interrupted-initialization recovery; never replaces an existing/corrupt active file.
   * Digest identifies bytes, not identity/authorization. Caller controls access to this API.
   */
  public Snapshot recoverMissing(String expectedPrevious)throws IOException{
    return locked(()->{
      if(read("active-state.bin")!=null)throw new IOException("STATE_ACTIVE_PRESENT");
      byte[] bytes=read("previous-state.bin");if(bytes==null)throw new IOException("STATE_PREVIOUS_ABSENT");
      Snapshot prior=decode(bytes);
      if(expectedPrevious==null||!prior.digest().equals(expectedPrevious))throw new IOException("STATE_PREVIOUS_MISMATCH");
      publish("active-state.bin",prior.encoded);return prior;
    });
  }
  public byte[] exportArchive(char[] phrase)throws IOException{
    Snapshot snapshot=load();return PortableStateArchive.seal(snapshot.chat,snapshot.knowledge,phrase);
  }
  public Snapshot importArchive(String expected,byte[] archive,char[] phrase)throws IOException{
    PortableStateArchive.Restored restored=PortableStateArchive.open(archive,phrase);
    return replace(expected,restored.chatBytes(),restored.knowledgeBytes());
  }
}
