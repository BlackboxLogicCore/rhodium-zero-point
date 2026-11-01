package de.rhodiumgermany.mamamobile;

import android.content.Context;
import android.util.AtomicFile;
import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.IOException;

/**
 * Local private Android app-storage only. Android device file-based encryption
 * protects app-private storage at the operating-system level. This class DOES
 * NOT provide additional per-file application encryption and must not claim so.
 * android:allowBackup="false"; no network access or external storage.
 *
 * Fail closed: damaged data raises IOException and is NEVER overwritten by
 * an automatically initialized empty archive.
 */
public final class PrivateChatStore {
  private final AtomicFile file;
  public PrivateChatStore(Context context)throws IOException{
    File dir=new File(context.getFilesDir(),"private-chat");
    if(!dir.isDirectory()&&!dir.mkdirs())throw new IOException("P0_CHAT_DIRECTORY_UNAVAILABLE");
    file=new AtomicFile(new File(dir,"rhodium-chat-ledger.bin"));
  }
  public ChatMemoryIndex load()throws IOException{
    File base=file.getBaseFile();
    if(!base.exists()&&!new File(base.getPath()+".bak").exists())
      return new ChatMemoryIndex();
    byte[] bytes;
    try(FileInputStream input=file.openRead();
        ByteArrayOutputStream buffer=new ByteArrayOutputStream()){
      byte[] block=new byte[8192];int n,total=0;
      while((n=input.read(block))!=-1){
        total+=n;
        if(total>ChatMemoryIndex.MAX_SERIALIZED_BYTES)
          throw new IOException("P0_CHAT_ARCHIVE_CAPACITY");
        buffer.write(block,0,n);
      }
      bytes=buffer.toByteArray();
    }
    return ChatMemoryIndex.deserialize(bytes);
  }
  public void save(ChatMemoryIndex archive)throws IOException{
    byte[] bytes=archive.serialize();
    FileOutputStream stream=null;
    try{
      stream=file.startWrite();
      stream.write(bytes);stream.getFD().sync();
      file.finishWrite(stream);
    }catch(IOException e){
      if(stream!=null)file.failWrite(stream);
      throw e;
    }
  }
}
