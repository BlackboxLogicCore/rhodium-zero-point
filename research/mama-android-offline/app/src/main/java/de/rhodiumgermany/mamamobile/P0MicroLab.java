package de.rhodiumgermany.mamamobile;

import java.io.ByteArrayOutputStream;
import java.io.DataInputStream;
import java.io.IOException;
import java.nio.ByteBuffer;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import java.util.zip.DataFormatException;
import java.util.zip.Deflater;
import java.util.zip.Inflater;

/**
 * Small native Java research sandbox: independently compares reversible
 * candidate encoders on selected local bytes, selects no-worse packet with
 * RAW fallback, verifies fresh unpack twice and SHA-256.
 *
 * NOT autonomous general intelligence. NOT an enwik9/Hutter proof: the size
 * of this shared Java/Android decoder is NOT included in packet comparisons.
 * No network, file writes, external commands, or production promotion.
 */
public final class P0MicroLab {
  private static final byte[] MAGIC={'R','H','M','5'};
  public static final int MAX_INPUT=256*1024;
  private static final int MAX_PACKET=MAX_INPUT*2+64;
  public static final int HEADER_BYTES=41;
  private static final String[] CODEC={"RAW","ZLIB_FAST","ZLIB_BALANCED",
    "ZLIB_MAX","RLE"};
  public static final class Result {
    public final int inputBytes,rawPacketBytes,selectedPacketBytes;
    public final String inputSha256,selectedCodec;
    public final int candidatesTested,roundtripPasses;
    public final boolean noPacketRegression,hutterComparable;
    Result(byte[] input,byte[] baseline,byte[] winner,int selected,int count){
      inputBytes=input.length;
      rawPacketBytes=baseline.length;
      selectedPacketBytes=winner.length;
      inputSha256=sha(input);
      selectedCodec=CODEC[selected];
      candidatesTested=count;
      roundtripPasses=2;
      noPacketRegression=winner.length<=baseline.length;
      hutterComparable=false;
    }
    public String summary(){
      return "P=0 lokale Forschung: "+candidatesTested+
        " reversible Varianten mit 2× SHA-256/Byte-Roundtrip geprüft. "+
        "Auswahl "+selectedCodec+" · Eingabe "+inputBytes+
        " Byte · Basis-Paket "+rawPacketBytes+" Byte · bestes Paket "+
        selectedPacketBytes+" Byte · Differenz "+
        (rawPacketBytes-selectedPacketBytes)+" Byte. "+
        "Keine Veränderung des Quelldokuments. "+
        "Dies ist kein Hutter-Prize-Nachweis; Decodergröße ist nicht enthalten.";
    }
  }
  private static byte[] digest(byte[] value){
    try{return MessageDigest.getInstance("SHA-256").digest(value);}
    catch(NoSuchAlgorithmException ex){throw new IllegalStateException("SHA256_MISSING",ex);}
  }
  private static String sha(byte[] value){
    StringBuilder s=new StringBuilder();
    for(byte b:digest(value))s.append(String.format("%02X",b&0xff));
    return s.toString();
  }
  private static byte[] zlib(byte[] data,int level){
    Deflater df=new Deflater(level,false);
    try{
      df.setInput(data);df.finish();
      ByteArrayOutputStream out=new ByteArrayOutputStream();
      byte[] buffer=new byte[4096];
      while(!df.finished()){
        int n=df.deflate(buffer);
        if(n==0)throw new IllegalStateException("P0_ZLIB_STALLED");
        out.write(buffer,0,n);
        if(out.size()>MAX_PACKET)throw new IllegalArgumentException("P0_ZLIB_OUTPUT_LIMIT");
      }
      return out.toByteArray();
    }finally{df.end();}
  }
  private static byte[] unzlib(byte[] compressed,int expected)throws IOException{
    Inflater decoder=new Inflater(false);
    try{
      decoder.setInput(compressed);
      ByteArrayOutputStream out=new ByteArrayOutputStream();
      byte[] buffer=new byte[4096];
      while(!decoder.finished()){
        int n;
        try{n=decoder.inflate(buffer);}
        catch(DataFormatException ex){throw new IOException("P0_ZLIB_INVALID",ex);}
        if(n==0){
          // Empty original input can legitimately finish with zero output.
          if(decoder.finished())break;
          if(decoder.needsInput()||decoder.needsDictionary())
            throw new IOException("P0_ZLIB_TRUNCATED_OR_DICTIONARY");
          throw new IOException("P0_ZLIB_STALLED");
        }
        if(out.size()+n>expected)throw new IOException("P0_ZLIB_OUTPUT_OVERFLOW");
        out.write(buffer,0,n);
      }
      if(decoder.getRemaining()!=0)throw new IOException("P0_ZLIB_TRAILING_DATA");
      return out.toByteArray();
    }finally{decoder.end();}
  }
  private static byte[] rle(byte[] data){
    ByteArrayOutputStream out=new ByteArrayOutputStream();
    for(int i=0;i<data.length;){
      int run=1;
      while(i+run<data.length&&run<255&&data[i+run]==data[i])run++;
      out.write(run);out.write(data[i]);i+=run;
    }
    return out.toByteArray();
  }
  private static byte[] unrle(byte[] data,int expected)throws IOException{
    if((data.length&1)!=0)throw new IOException("P0_RLE_TRUNCATED");
    ByteArrayOutputStream out=new ByteArrayOutputStream();
    for(int i=0;i<data.length;i+=2){
      int length=data[i]&0xff;
      if(length==0||out.size()+length>expected)throw new IOException("P0_RLE_RUN_INVALID");
      for(int n=0;n<length;n++)out.write(data[i+1]);
    }
    return out.toByteArray();
  }
  private static byte[] payload(byte[] data,int code){
    switch(code){
      case 0:return data.clone();
      case 1:return zlib(data,1);
      case 2:return zlib(data,6);
      case 3:return zlib(data,9);
      case 4:return rle(data);
      default:throw new IllegalArgumentException("P0_CODEC_UNKNOWN");
    }
  }
  private static byte[] restorePayload(byte[] data,int code,int expected)throws IOException{
    switch(code){
      case 0:return data;
      case 1:case 2:case 3:return unzlib(data,expected);
      case 4:return unrle(data,expected);
      default:throw new IOException("P0_CODEC_UNKNOWN");
    }
  }
  public static byte[] pack(byte[] data,int code){
    if(data==null||data.length>MAX_INPUT||code<0||code>=CODEC.length)
      throw new IllegalArgumentException("P0_MICROLAB_INPUT_INVALID");
    byte[] body=payload(data,code);
    if(body.length>MAX_PACKET-HEADER_BYTES)
      throw new IllegalArgumentException("P0_MICROLAB_PACKET_OVERSIZE");
    ByteBuffer packet=ByteBuffer.allocate(HEADER_BYTES+body.length);
    packet.put(MAGIC);packet.put((byte)code);
    packet.putInt(data.length);packet.put(digest(data));packet.put(body);
    return packet.array();
  }
  public static byte[] unpack(byte[] packet)throws IOException{
    if(packet==null||packet.length<HEADER_BYTES||packet.length>MAX_PACKET)
      throw new IOException("P0_PACKET_SIZE");
    ByteBuffer header=ByteBuffer.wrap(packet);
    for(byte m:MAGIC)if(header.get()!=m)throw new IOException("P0_PACKET_MAGIC");
    int code=header.get()&255;
    if(code>=CODEC.length)throw new IOException("P0_PACKET_CODEC");
    int expected=header.getInt();
    if(expected<0||expected>MAX_INPUT)throw new IOException("P0_PACKET_UNPACK_SIZE");
    byte[] expectedSha=new byte[32];
    header.get(expectedSha);
    byte[] payload=Arrays.copyOfRange(packet,HEADER_BYTES,packet.length);
    byte[] original=restorePayload(payload,code,expected);
    if(original.length!=expected||!MessageDigest.isEqual(digest(original),expectedSha))
      throw new IOException("P0_PACKET_SHA_OR_LENGTH");
    return original;
  }
  public static Result research(byte[] data)throws IOException{
    if(data==null||data.length>MAX_INPUT)
      throw new IOException("P0_MICROLAB_INPUT_LIMIT");
    byte[] baseline=pack(data,0);
    byte[] best=baseline;int selected=0;
    int checked=0;
    for(int code=0;code<CODEC.length;code++){
      byte[] proposal;
      try{proposal=pack(data,code);}
      catch(IllegalArgumentException exception){continue;}
      for(int round=0;round<2;round++){
        byte[] rebuilt=unpack(proposal);
        if(!Arrays.equals(data,rebuilt)||!Arrays.equals(digest(data),digest(rebuilt)))
          throw new IOException("P0_MICROLAB_ROUNDTRIP_FAIL");
      }
      checked++;
      if(proposal.length<best.length){best=proposal;selected=code;}
    }
    if(checked<1||best.length>baseline.length)
      throw new IOException("P0_MICROLAB_NO_VALID_BASELINE");
    byte[] corrupt=best.clone();corrupt[9]^=1;
    try{unpack(corrupt);throw new IOException("P0_MICROLAB_CORRUPT_ACCEPTED");}
    catch(IOException expected){
      if(expected.getMessage().equals("P0_MICROLAB_CORRUPT_ACCEPTED"))throw expected;
    }
    return new Result(data,baseline,best,selected,checked);
  }
}
