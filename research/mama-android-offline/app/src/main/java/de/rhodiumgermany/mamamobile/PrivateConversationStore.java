package de.rhodiumgermany.mamamobile;

import android.content.Context;
import android.security.keystore.KeyGenParameterSpec;
import android.security.keystore.KeyProperties;
import android.util.Base64;
import org.json.JSONObject;
import org.json.JSONArray;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.security.KeyStore;
import java.security.SecureRandom;
import javax.crypto.Cipher;
import javax.crypto.KeyGenerator;
import javax.crypto.SecretKey;
import javax.crypto.spec.GCMParameterSpec;

/** All chat records are encrypted locally with an AndroidKeyStore AES-256-GCM key.
 * Zero network access, zero third-party dependencies. No plaintext logs.
 */
public final class PrivateConversationStore {
  private static final String ALIAS="RHODIUM_MAMA_OWNER_CHAT_AES256_GCM_V1";
  private static final int MAX_LINE=20000;
  private final File file;
  private final SecretKey key;
  public PrivateConversationStore(Context ctx)throws Exception {
    file=new File(ctx.getFilesDir(),"owner-chat-v1.encjsonl");
    KeyStore ks=KeyStore.getInstance("AndroidKeyStore");ks.load(null);
    if(!ks.containsAlias(ALIAS)){
      KeyGenerator kg=KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_AES,"AndroidKeyStore");
      KeyGenParameterSpec spec=new KeyGenParameterSpec.Builder(ALIAS,KeyProperties.PURPOSE_ENCRYPT|KeyProperties.PURPOSE_DECRYPT)
        .setBlockModes(KeyProperties.BLOCK_MODE_GCM)
        .setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE)
        .setKeySize(256).build();
      kg.init(spec);kg.generateKey();
    }
    key=(SecretKey)ks.getKey(ALIAS,null);
  }
  public synchronized void add(String speaker,String message)throws Exception {
    if(message==null||message.length()>6000)throw new IllegalArgumentException("MESSAGE_SIZE_INVALID");
    if(!"owner".equals(speaker)&&!"mama".equals(speaker)&&!"note".equals(speaker))
      throw new SecurityException("SPEAKER_NOT_ALLOWED");
    if(file.exists()&&file.length()>1024L*1024L)throw new IllegalStateException("PRIVATER_CHAT_SPEICHER_VOLL");
    JSONObject msg=new JSONObject();msg.put("speaker",speaker);msg.put("message",message);
    msg.put("time_utc",java.time.Instant.now().toString());
    byte[] plain=msg.toString().getBytes(StandardCharsets.UTF_8);
    Cipher cipher=Cipher.getInstance("AES/GCM/NoPadding");
    cipher.init(Cipher.ENCRYPT_MODE,key);
    byte[] iv=cipher.getIV(), enc=cipher.doFinal(plain);
    JSONObject row=new JSONObject();
    row.put("iv",Base64.encodeToString(iv,Base64.NO_WRAP));
    row.put("data",Base64.encodeToString(enc,Base64.NO_WRAP));
    byte[] bytes=(row.toString()+"\n").getBytes(StandardCharsets.UTF_8);
    try(FileOutputStream out=new FileOutputStream(file,true)){out.write(bytes);out.getFD().sync();}
    java.util.Arrays.fill(plain,(byte)0);
  }
  public synchronized JSONArray recent(int max)throws Exception{
    JSONArray all=new JSONArray();
    if(!file.isFile())return all;
    if(file.length()>1024L*1024L+MAX_LINE)throw new IllegalStateException("CHAT_FILE_BOUND");
    try(BufferedReader br=new BufferedReader(new InputStreamReader(new FileInputStream(file),StandardCharsets.UTF_8))){
      String line;
      while((line=br.readLine())!=null){
        if(line.length()>MAX_LINE)throw new SecurityException("CHAT_LINE_TOO_LARGE");
        if(line.trim().isEmpty())continue;
        JSONObject row=new JSONObject(line);
        byte[] iv=Base64.decode(row.getString("iv"),Base64.NO_WRAP);
        byte[] enc=Base64.decode(row.getString("data"),Base64.NO_WRAP);
        if(iv.length!=12)throw new SecurityException("CHAT_IV_INVALID");
        Cipher cipher=Cipher.getInstance("AES/GCM/NoPadding");
        cipher.init(Cipher.DECRYPT_MODE,key,new GCMParameterSpec(128,iv));
        byte[] plain=cipher.doFinal(enc);
        all.put(new JSONObject(new String(plain,StandardCharsets.UTF_8)));
        java.util.Arrays.fill(plain,(byte)0);
      }
    }
    int start=Math.max(0,all.length()-Math.max(1,Math.min(max,100)));
    JSONArray result=new JSONArray();
    for(int i=start;i<all.length();i++)result.put(all.getJSONObject(i));
    return result;
  }
  public synchronized int count()throws Exception{
    return recent(100).length();
  }
}