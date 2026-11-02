package de.rhodiumgermany.mamamobile;

import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.io.DataInputStream;
import java.io.DataOutputStream;
import java.io.IOException;
import java.nio.ByteBuffer;
import java.nio.charset.StandardCharsets;
import java.security.GeneralSecurityException;
import java.security.SecureRandom;
import java.util.Arrays;
import javax.crypto.AEADBadTagException;
import javax.crypto.Cipher;
import javax.crypto.SecretKeyFactory;
import javax.crypto.spec.GCMParameterSpec;
import javax.crypto.spec.PBEKeySpec;
import javax.crypto.spec.SecretKeySpec;

/**
 * Portable encrypted data archive, independent of device-local Keystore keys.
 * Only existing chat/knowledge serializations are accepted. No credentials,
 * app binaries, executable capabilities, network, file writes or activation.
 * Callers must supply a coherent snapshot and retain their own recovery phrase.
 */
public final class PortableStateArchive {
  private static final byte[] MAGIC="RHSTATE1".getBytes(StandardCharsets.US_ASCII);
  private static final int ITERATIONS=600000, HEADER=44, TAG=16;
  public static final int MAX_PLAINTEXT=ChatMemoryIndex.MAX_SERIALIZED_BYTES+LocalKnowledgeIndex.MAX_ARCHIVE_BYTES+8;
  public static final int MAX_ARCHIVE_BYTES=MAX_PLAINTEXT+HEADER+TAG;
  private PortableStateArchive(){}

  public static final class Restored {
    private final byte[] chat,knowledge;
    private Restored(byte[] c,byte[] k){chat=c.clone();knowledge=k.clone();}
    public byte[] chatBytes(){return chat.clone();}
    public byte[] knowledgeBytes(){return knowledge.clone();}
    public ChatMemoryIndex chat()throws IOException{return ChatMemoryIndex.deserialize(chat);}
    public LocalKnowledgeIndex knowledge()throws IOException{return LocalKnowledgeIndex.deserialize(knowledge);}
  }

  private static void password(char[] password)throws IOException{
    if(password==null||password.length<12||password.length>1024)
      throw new IOException("P0_ARCHIVE_RECOVERY_PHRASE_LENGTH");
  }
  private static byte[] key(char[] password,byte[] salt)throws GeneralSecurityException{
    PBEKeySpec spec=new PBEKeySpec(password,salt,ITERATIONS,256);
    try{return SecretKeyFactory.getInstance("PBKDF2WithHmacSHA256").generateSecret(spec).getEncoded();}
    finally{spec.clearPassword();}
  }
  private static void validate(byte[] chat,byte[] knowledge)throws IOException{
    if(chat==null||knowledge==null||chat.length>ChatMemoryIndex.MAX_SERIALIZED_BYTES
        ||knowledge.length>LocalKnowledgeIndex.MAX_ARCHIVE_BYTES)
      throw new IOException("P0_ARCHIVE_PAYLOAD_SIZE");
    if(!Arrays.equals(chat,ChatMemoryIndex.deserialize(chat).serialize())
        ||!Arrays.equals(knowledge,LocalKnowledgeIndex.deserialize(knowledge).serialize()))
      throw new IOException("P0_ARCHIVE_NONCANONICAL_STATE");
  }
  public static byte[] seal(byte[] chat,byte[] knowledge,char[] recoveryPhrase)throws IOException{
    password(recoveryPhrase);
    if(chat==null||knowledge==null)throw new IOException("P0_ARCHIVE_PAYLOAD_MISSING");
    if(chat.length>ChatMemoryIndex.MAX_SERIALIZED_BYTES||knowledge.length>LocalKnowledgeIndex.MAX_ARCHIVE_BYTES)
      throw new IOException("P0_ARCHIVE_PAYLOAD_SIZE");
    byte[] c=chat.clone(),k=knowledge.clone(),plain=null,derived=null;
    try{
      validate(c,k);
      ByteArrayOutputStream buffer=new ByteArrayOutputStream();
      DataOutputStream out=new DataOutputStream(buffer);
      out.writeInt(c.length);out.write(c);out.writeInt(k.length);out.write(k);out.flush();
      plain=buffer.toByteArray();
      byte[] salt=new byte[16],iv=new byte[12];SecureRandom random=new SecureRandom();
      random.nextBytes(salt);random.nextBytes(iv);
      byte[] header=ByteBuffer.allocate(HEADER).put(MAGIC).putInt(ITERATIONS).put(salt).put(iv).putInt(plain.length).array();
      derived=key(recoveryPhrase,salt);
      Cipher cipher=Cipher.getInstance("AES/GCM/NoPadding");
      cipher.init(Cipher.ENCRYPT_MODE,new SecretKeySpec(derived,"AES"),new GCMParameterSpec(128,iv));
      cipher.updateAAD(header);
      byte[] encrypted=cipher.doFinal(plain);
      return ByteBuffer.allocate(header.length+encrypted.length).put(header).put(encrypted).array();
    }catch(GeneralSecurityException ex){throw new IOException("P0_ARCHIVE_CRYPTO_UNAVAILABLE",ex);}
    finally{
      Arrays.fill(c,(byte)0);Arrays.fill(k,(byte)0);
      if(plain!=null)Arrays.fill(plain,(byte)0);if(derived!=null)Arrays.fill(derived,(byte)0);
    }
  }

  /** Returns both validated states together; never changes the currently active state. */
  public static Restored open(byte[] archive,char[] recoveryPhrase)throws IOException{
    password(recoveryPhrase);
    if(archive==null||archive.length<HEADER+TAG||archive.length>MAX_ARCHIVE_BYTES)
      throw new IOException("P0_ARCHIVE_SIZE");
    byte[] encoded=archive.clone(),plain=null,derived=null,chat=null,knowledge=null;
    try{
      ByteBuffer in=ByteBuffer.wrap(encoded);
      byte[] magic=new byte[8];in.get(magic);
      if(!Arrays.equals(magic,MAGIC)||in.getInt()!=ITERATIONS)throw new IOException("P0_ARCHIVE_FORMAT");
      byte[] salt=new byte[16],iv=new byte[12];in.get(salt);in.get(iv);
      int size=in.getInt();
      if(size<8||size>MAX_PLAINTEXT||encoded.length!=HEADER+size+TAG)
        throw new IOException("P0_ARCHIVE_SIZE");
      derived=key(recoveryPhrase,salt);
      Cipher cipher=Cipher.getInstance("AES/GCM/NoPadding");
      cipher.init(Cipher.DECRYPT_MODE,new SecretKeySpec(derived,"AES"),new GCMParameterSpec(128,iv));
      cipher.updateAAD(encoded,0,HEADER);
      plain=cipher.doFinal(encoded,HEADER,encoded.length-HEADER);
      DataInputStream data=new DataInputStream(new ByteArrayInputStream(plain));
      int n=data.readInt();
      if(n<0||n>ChatMemoryIndex.MAX_SERIALIZED_BYTES||n>data.available()-4)throw new IOException("P0_ARCHIVE_CHAT_SIZE");
      chat=new byte[n];data.readFully(chat);n=data.readInt();
      if(n<0||n>LocalKnowledgeIndex.MAX_ARCHIVE_BYTES||n!=data.available())throw new IOException("P0_ARCHIVE_KNOWLEDGE_SIZE");
      knowledge=new byte[n];data.readFully(knowledge);validate(chat,knowledge);
      return new Restored(chat,knowledge);
    }catch(AEADBadTagException ex){throw new IOException("P0_ARCHIVE_AUTH_FAILED");}
    catch(GeneralSecurityException ex){throw new IOException("P0_ARCHIVE_CRYPTO_UNAVAILABLE",ex);}
    finally{
      if(plain!=null)Arrays.fill(plain,(byte)0);if(derived!=null)Arrays.fill(derived,(byte)0);
      if(chat!=null)Arrays.fill(chat,(byte)0);if(knowledge!=null)Arrays.fill(knowledge,(byte)0);
    }
  }
}
