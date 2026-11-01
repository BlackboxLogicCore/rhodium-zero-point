package de.rhodiumgermany.mamamobile;

import android.content.Context;
import android.util.AtomicFile;
import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.IOException;

/**
 * Completely private, local, atomic knowledge archive.
 * No cloud sync, no network, no write to the selected original document.
 * Original file corruption causes a fail-closed refusal, never reset.
 */
public final class PrivateKnowledgeStore {
  private final AtomicFile file;
  public PrivateKnowledgeStore(Context context)throws IOException{
    File dir=new File(context.getFilesDir(),"private-knowledge");
    if(!dir.isDirectory()&&!dir.mkdirs())throw new IOException("P0_KNOWLEDGE_DIRECTORY_UNAVAILABLE");
    file=new AtomicFile(new File(dir,"rhodium-sources.bin"));
  }
  public LocalKnowledgeIndex load()throws IOException{
    File base=file.getBaseFile();
    if(!base.exists()&&!new File(base.getPath()+".bak").exists()){
      return new LocalKnowledgeIndex();
    }
    try(FileInputStream in=file.openRead();ByteArrayOutputStream buffer=new ByteArrayOutputStream()){
      byte[] block=new byte[8192];int n,total=0;
      while((n=in.read(block))!=-1){
        total+=n;
        if(total>LocalKnowledgeIndex.MAX_ARCHIVE_BYTES)throw new IOException("P0_KNOWLEDGE_ARCHIVE_OVERFLOW");
        buffer.write(block,0,n);
      }
      return LocalKnowledgeIndex.deserialize(buffer.toByteArray());
    }
  }
  public void save(LocalKnowledgeIndex contents)throws IOException{
    byte[] data=contents.serialize();
    FileOutputStream stream=null;
    try{
      stream=file.startWrite();stream.write(data);stream.getFD().sync();
      file.finishWrite(stream);
    }catch(IOException ex){
      if(stream!=null)file.failWrite(stream);
      throw ex;
    }
  }
}
