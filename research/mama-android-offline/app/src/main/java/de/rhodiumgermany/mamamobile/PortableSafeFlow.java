package de.rhodiumgermany.mamamobile;

import java.nio.ByteBuffer;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.SecureRandom;
import java.util.Arrays;
import javax.crypto.Cipher;
import javax.crypto.SecretKeyFactory;
import javax.crypto.spec.GCMParameterSpec;
import javax.crypto.spec.PBEKeySpec;
import javax.crypto.spec.SecretKeySpec;
import org.json.JSONObject;

/** Native private research container. No network and no foreign library.
 * This packet format is separate from the legacy browser SafeFlow format.
 * It deliberately makes no compression or tiny-seed claim.
 */
public final class PortableSafeFlow {
  private static final byte[] MAGIC="RGMPKT02".getBytes(StandardCharsets.US_ASCII);
  private static final int SALT_SIZE=16, NONCE_SIZE=12, HASH_SIZE=32, TAG_SIZE=16;
  public static final int MAX_PLAINTEXT=24*1024*1024;
  private static final int HEADER=8+1+SALT_SIZE+NONCE_SIZE+4+HASH_SIZE;
  private static final int ITERATIONS=260000;
  private static final SecureRandom RANDOM=new SecureRandom();
  private PortableSafeFlow(){}

  private static SecretKeySpec key(char[] pass,byte[] salt)throws Exception{
    if(pass==null||pass.length<12)throw new SecurityException("KENNWORT_MINDESTENS_12_ZEICHEN");
    PBEKeySpec spec=new PBEKeySpec(pass,salt,ITERATIONS,256);
    byte[] raw=null;
    try{
      raw=SecretKeyFactory.getInstance("PBKDF2WithHmacSHA256").generateSecret(spec).getEncoded();
      return new SecretKeySpec(raw,"AES");
    }finally{
      spec.clearPassword();
      if(raw!=null)Arrays.fill(raw,(byte)0);
    }
  }
  public static byte[] pack(byte[] original,char[] password)throws Exception{
    if(original==null||original.length>MAX_PLAINTEXT)throw new SecurityException("MAX_24_MIB");
    byte[] salt=new byte[SALT_SIZE],nonce=new byte[NONCE_SIZE];
    RANDOM.nextBytes(salt);RANDOM.nextBytes(nonce);
    byte[] digest=MessageDigest.getInstance("SHA-256").digest(original);
    ByteBuffer h=ByteBuffer.allocate(HEADER);
    h.put(MAGIC).put((byte)1).put(salt).put(nonce).putInt(original.length).put(digest);
    byte[] header=h.array();
    Cipher c=Cipher.getInstance("AES/GCM/NoPadding");
    c.init(Cipher.ENCRYPT_MODE,key(password,salt),new GCMParameterSpec(128,nonce));
    c.updateAAD(header);
    byte[] encrypted=c.doFinal(original);
    byte[] out=new byte[HEADER+encrypted.length];
    System.arraycopy(header,0,out,0,HEADER);
    System.arraycopy(encrypted,0,out,HEADER,encrypted.length);
    Arrays.fill(encrypted,(byte)0);
    return out;
  }
  public static byte[] unpack(byte[] container,char[] password)throws Exception{
    if(container==null||container.length<HEADER+TAG_SIZE||
       container.length>HEADER+MAX_PLAINTEXT+TAG_SIZE)
      throw new SecurityException("PAKET_GROESSE_UNGUELTIG");
    ByteBuffer b=ByteBuffer.wrap(container);
    byte[] magic=new byte[8];b.get(magic);
    if(!MessageDigest.isEqual(magic,MAGIC))throw new SecurityException("UNBEKANNTES_PAKETFORMAT");
    if(b.get()!=1)throw new SecurityException("FORMAT_VERSION_UNBEKANNT");
    byte[] salt=new byte[SALT_SIZE],nonce=new byte[NONCE_SIZE],hash=new byte[HASH_SIZE];
    b.get(salt);b.get(nonce);
    int length=b.getInt();
    b.get(hash);
    if(length<0||length>MAX_PLAINTEXT||container.length!=HEADER+length+TAG_SIZE)
      throw new SecurityException("PAKET_LAENGE_UNGUELTIG");
    Cipher c=Cipher.getInstance("AES/GCM/NoPadding");
    c.init(Cipher.DECRYPT_MODE,key(password,salt),new GCMParameterSpec(128,nonce));
    c.updateAAD(container,0,HEADER);
    byte[] restored=c.doFinal(container,HEADER,container.length-HEADER);
    byte[] sha=MessageDigest.getInstance("SHA-256").digest(restored);
    if(restored.length!=length||!MessageDigest.isEqual(sha,hash)){
      Arrays.fill(restored,(byte)0);
      throw new SecurityException("SHA256_INTEGRITAETSFEHLER");
    }
    return restored;
  }
  public static JSONObject selfTest()throws Exception{
    JSONObject o=new JSONObject();
    o.put("schema","RHODIUM_ANDROID_NATIVE_SAFE_FLOW_RESEARCH_V2");
    o.put("format","RGMPKT02");o.put("encryption","AES-256-GCM");
    o.put("kdf","PBKDF2-HMAC-SHA256");o.put("kdf_iterations",ITERATIONS);
    o.put("legacy_safe_flow_interoperability_verified",false);
    o.put("tiny_seed_compression_claim",false);
    int tests=0,passed=0;
    byte[][] samples={new byte[0],new byte[1],new byte[1024],new byte[65536],new byte[131072]};
    Arrays.fill(samples[2],(byte)0xAB);
    for(int i=0;i<samples[3].length;i++)samples[3][i]=(byte)i;
    new SecureRandom().nextBytes(samples[4]);
    for(byte[] original:samples){
      char[] pass="Rhodium-Research-Demo-2026".toCharArray();
      try{
        byte[] packet=pack(original,pass);
        byte[] output=unpack(packet,pass);
        tests++;
        if(Arrays.equals(original,output))passed++;
        Arrays.fill(output,(byte)0);
      }finally{Arrays.fill(pass,'\0');}
    }
    byte[] sample="testdata-for-authentication".getBytes(StandardCharsets.UTF_8);
    char[] pass="Rhodium-Research-Demo-2026".toCharArray();
    byte[] pack=pack(sample,pass);
    pack[pack.length-1]^=1;
    tests++;
    try{unpack(pack,pass);}catch(Exception expected){passed++;}
    pack=pack(sample,pass);
    char[] wrong="Rhodium-Wrong-Password-2026".toCharArray();
    tests++;
    try{unpack(pack,wrong);}catch(Exception expected){passed++;}
    Arrays.fill(pass,'\0');Arrays.fill(wrong,'\0');
    pack=pack(sample,"Rhodium-Research-Demo-2026".toCharArray());
    pack[8]=99;tests++;
    try{unpack(pack,"Rhodium-Research-Demo-2026".toCharArray());}catch(Exception expected){passed++;}
    o.put("tests",tests);o.put("passes",passed);o.put("status",tests==passed?"PASS":"FAIL");
    return o;
  }
}
