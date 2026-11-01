package de.rhodiumgermany.mamamobile;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.Arrays;
import javax.crypto.AEADBadTagException;
import org.json.JSONObject;

/** Independent JDK 17 CI tests with no external packages.
 * Uses exactly the Android source of PortableSafeFlow.
 */
public final class VerifyNativeCrypto {
  private static void check(boolean b,String message){
    if(!b)throw new AssertionError(message);
  }
  public static void main(String[] args)throws Exception{
    JSONObject result=PortableSafeFlow.selfTest();
    check("PASS".equals(result.getString("status")),"crypto suite FAIL");
    check(result.getInt("tests")==8&&result.getInt("passes")==8,"expected 8/8");
    char[] secret="test-password-here-123456".toCharArray();
    byte[] input="Rhodium native port restores bytes exactly \0!".getBytes(StandardCharsets.UTF_8);
    byte[] packet=PortableSafeFlow.pack(input,secret);
    byte[] restored=PortableSafeFlow.unpack(packet,secret);
    check(Arrays.equals(input,restored),"bit identical roundtrip");
    check(MessageDigest.isEqual(MessageDigest.getInstance("SHA-256").digest(input),
      MessageDigest.getInstance("SHA-256").digest(restored)),"hash mismatch");
    check(!Arrays.equals(input,packet),"ciphertext must differ from plaintext");
    byte[] modified=packet.clone();modified[10]^=0x40;
    boolean rejected=false;
    try{PortableSafeFlow.unpack(modified,secret);}catch(Exception expected){rejected=true;}
    check(rejected,"authenticated header tampering not rejected");
    byte[] truncated=Arrays.copyOf(packet,packet.length-1);
    rejected=false;
    try{PortableSafeFlow.unpack(truncated,secret);}catch(Exception expected){rejected=true;}
    check(rejected,"truncated package not rejected");
    byte[] large=new byte[PortableSafeFlow.MAX_PLAINTEXT+1];
    rejected=false;
    try{PortableSafeFlow.pack(large,secret);}catch(SecurityException expected){rejected=true;}
    check(rejected,"24 MiB limit not enforced");
    char[] tooShort="short".toCharArray();
    rejected=false;
    try{PortableSafeFlow.pack(input,tooShort);}catch(SecurityException expected){rejected=true;}
    check(rejected,"password min length not enforced");
    Arrays.fill(secret,'\0');Arrays.fill(tooShort,'\0');Arrays.fill(restored,(byte)0);
    System.out.println("PASS: Android-source AES-256-GCM selftest 8/8 and 5 extra JVM safety checks");
  }
}
