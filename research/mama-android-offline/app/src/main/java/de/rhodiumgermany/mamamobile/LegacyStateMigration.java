package de.rhodiumgermany.mamamobile;

import java.io.*;
import java.nio.ByteBuffer;
import java.nio.channels.FileChannel;
import java.nio.channels.FileLock;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.Arrays;
import static java.nio.file.StandardOpenOption.*;
import static java.nio.file.LinkOption.NOFOLLOW_LINKS;

/** Read-only legacy capture, byte-verified private backup, then one shared initialization.
 * Never invokes AtomicFile.openRead (which may rename/delete recovery files).
 * No original legacy file is written, deleted or renamed. No network or key access.
 */
public final class LegacyStateMigration {
  private LegacyStateMigration(){}
  private static final String[] NAMES={"chat-base.bin","chat-bak.bin","chat-new.bin","knowledge-base.bin","knowledge-bak.bin","knowledge-new.bin"};
  private static final String[] PATHS={"private-chat/rhodium-chat-ledger.bin","private-chat/rhodium-chat-ledger.bin.bak","private-chat/rhodium-chat-ledger.bin.new",
    "private-knowledge/rhodium-sources.bin","private-knowledge/rhodium-sources.bin.bak","private-knowledge/rhodium-sources.bin.new"};
  private static final int MAX=PortableStateArchive.MAX_ARCHIVE_BYTES;
  private static boolean present(Path p){return !Files.notExists(p,NOFOLLOW_LINKS);}
  private static byte[] read(Path p,int max)throws IOException{
    if(!present(p))return null;
    if(Files.isSymbolicLink(p.getParent())||!Files.isRegularFile(p,NOFOLLOW_LINKS))throw new IOException("LEGACY_NOT_REGULAR_FILE");
    try(InputStream in=Files.newInputStream(p,READ,NOFOLLOW_LINKS);ByteArrayOutputStream out=new ByteArrayOutputStream()){
      byte[] block=new byte[8192];int n;
      while((n=in.read(block))!=-1){if(out.size()>max-n)throw new IOException("LEGACY_SIZE");out.write(block,0,n);}return out.toByteArray();
    }
  }
  private static String sha(byte[] b){
    try{StringBuilder s=new StringBuilder();for(byte v:MessageDigest.getInstance("SHA-256").digest(b))s.append(String.format("%02x",v&255));return s.toString();}
    catch(NoSuchAlgorithmException e){throw new AssertionError(e);}
  }
  private static void preserve(Path target,byte[] data)throws IOException{
    byte[] existing=read(target,MAX);
    if(existing==null){
      try(FileChannel channel=FileChannel.open(target,CREATE_NEW,WRITE,NOFOLLOW_LINKS)){
        ByteBuffer buffer=ByteBuffer.wrap(data);while(buffer.hasRemaining())channel.write(buffer);channel.force(true);
      }
      existing=read(target,MAX);
    }
    if(!Arrays.equals(data,existing)||!sha(data).equals(sha(existing)))throw new IOException("LEGACY_BACKUP_MISMATCH_PRESERVED");
  }
  private static int chosen(byte[][] values,int base)throws IOException{
    if(values[base+1]!=null)return base+1; // Android AtomicFile's .bak recovery precedence.
    if(values[base]!=null)return base;
    if(values[base+2]!=null)throw new IOException("LEGACY_PENDING_WITHOUT_COMMITTED_STATE");
    return -1;
  }
  public static synchronized AtomicUserStateRepository open(Path appFiles)throws IOException{
    Path root=appFiles.toRealPath(),shared=root.resolve("shared-user-state-v1");
    if(Files.isSymbolicLink(shared))throw new IOException("LEGACY_SHARED_DIRECTORY_SYMLINK");
    Files.createDirectories(shared);
    try(FileChannel channel=FileChannel.open(shared.resolve("legacy-migration.lock"),CREATE,WRITE,NOFOLLOW_LINKS);
        FileLock ignored=channel.lock()){
      AtomicUserStateRepository repo=new AtomicUserStateRepository(shared);
      // A previous-only or corrupt shared state is never remigrated from older legacy data.
      if(present(shared.resolve("active-state.bin"))||present(shared.resolve("previous-state.bin"))){repo.load();return repo;}
      byte[][] values=new byte[PATHS.length][];
      for(int i=0;i<PATHS.length;i++)values[i]=read(root.resolve(PATHS[i]),i<3?ChatMemoryIndex.MAX_SERIALIZED_BYTES:LocalKnowledgeIndex.MAX_ARCHIVE_BYTES);
      int ci=chosen(values,0),ki=chosen(values,3);
      byte[] c=ci<0?new ChatMemoryIndex().serialize():values[ci];
      byte[] k=ki<0?new LocalKnowledgeIndex().serialize():values[ki];
      if(!Arrays.equals(c,ChatMemoryIndex.deserialize(c).serialize())||!Arrays.equals(k,LocalKnowledgeIndex.deserialize(k).serialize()))throw new IOException("LEGACY_NONCANONICAL");
      Path backup=shared.resolve("legacy-preserved-v1");
      if(Files.isSymbolicLink(backup))throw new IOException("LEGACY_BACKUP_DIRECTORY_SYMLINK");Files.createDirectories(backup);
      StringBuilder manifest=new StringBuilder("{\"format\":\"RHODIUM_LEGACY_CAPTURE_V1\",\"selected_chat\":").append(ci).append(",\"selected_knowledge\":").append(ki).append(",\"objects\":[");
      for(int i=0;i<values.length;i++){
        if(i>0)manifest.append(',');manifest.append("{\"name\":\"").append(NAMES[i]).append("\",\"present\":").append(values[i]!=null);
        if(values[i]!=null){preserve(backup.resolve(NAMES[i]),values[i]);manifest.append(",\"bytes\":").append(values[i].length).append(",\"sha256\":\"").append(sha(values[i])).append('"');}
        manifest.append('}');
      }
      manifest.append("]}\n");preserve(backup.resolve("LEGACY-MANIFEST.json"),manifest.toString().getBytes(StandardCharsets.UTF_8));
      for(int i=0;i<values.length;i++)if(!Arrays.equals(values[i],read(root.resolve(PATHS[i]),i<3?ChatMemoryIndex.MAX_SERIALIZED_BYTES:LocalKnowledgeIndex.MAX_ARCHIVE_BYTES)))throw new IOException("LEGACY_CHANGED_DURING_CAPTURE");
      // Only after all backups and a second original read are verified.
      repo.initialize(c,k);return repo;
    }
  }
}
