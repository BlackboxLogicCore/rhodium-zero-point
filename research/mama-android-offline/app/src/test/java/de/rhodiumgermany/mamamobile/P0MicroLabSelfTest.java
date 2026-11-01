package de.rhodiumgermany.mamamobile;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.util.Arrays;
import java.util.Random;

/** Pure Java local research microbench, not Hutter benchmark. */
public final class P0MicroLabSelfTest {
  private static int n=0;
  private static void ok(String name,boolean valid){if(!valid)throw new AssertionError(name);n++;}
  private interface Action {void run()throws Exception;}
  private static void deny(String name,Action action)throws Exception{
    boolean denied=false;
    try{action.run();}catch(IOException|IllegalArgumentException expected){denied=true;}
    ok(name,denied);
  }
  public static void main(String[] args)throws Exception{
    byte[][] corpus={
      new byte[0],new byte[]{0},new byte[]{65},new byte[]{0,1,2,3,4,5},
      new byte[4096],"Lerne aus lokalen Daten. ".repeat(900).getBytes(StandardCharsets.UTF_8),
      "Änderung SHA-256 P=0".repeat(1000).getBytes(StandardCharsets.UTF_8),
      "AB".repeat(8192).getBytes(StandardCharsets.UTF_8),
      "ACGT".repeat(4096).getBytes(StandardCharsets.UTF_8),
      new byte[2048],new byte[65535]
    };
    Arrays.fill(corpus[9],(byte)0xA5);
    Random rng=new Random(4212026);
    rng.nextBytes(corpus[10]);
    int improved=0,baseline=0;
    for(byte[] item:corpus){
      P0MicroLab.Result r=P0MicroLab.research(item);
      ok("no_regression_case_"+item.length,r.noPacketRegression);
      ok("2_roundtrips_"+item.length,r.roundtripPasses==2);
      ok("sha_recorded_"+item.length,r.inputSha256.matches("[0-9A-F]{64}"));
      ok("candidate_count_"+item.length,r.candidatesTested>=1&&r.candidatesTested<=5);
      ok("not_hutter_comparable_"+item.length,!r.hutterComparable);
      ok("sha_full_packet_"+item.length,Arrays.equals(P0MicroLab.unpack(P0MicroLab.pack(item,0)),item));
      if(r.selectedPacketBytes<r.rawPacketBytes)improved++;else baseline++;
    }
    ok("compressible_inputs_improved",improved>=3);
    ok("small_inputs_keep_raw",baseline>=3);
    for(int i=0;i<30;i++){
      byte[] randomized=new byte[i*257+31];
      rng.nextBytes(randomized);
      P0MicroLab.Result r=P0MicroLab.research(randomized);
      ok("random_no_worse_"+i,r.selectedPacketBytes<=r.rawPacketBytes);
      ok("random_sha_"+i,r.inputSha256.matches("[0-9A-F]{64}"));
    }
    byte[] valid=P0MicroLab.pack("ABCABCABCABCABCABC".getBytes(StandardCharsets.UTF_8),2);
    byte[] invalid=valid.clone();invalid[0]='Z';
    byte[] invalidMagic=invalid;
    deny("wrong_magic",()->P0MicroLab.unpack(invalidMagic));
    invalid=valid.clone();invalid[4]=(byte)255;
    byte[] invalidCodec=invalid;
    deny("unknown_codec",()->P0MicroLab.unpack(invalidCodec));
    invalid=valid.clone();invalid[9]^=1;
    byte[] invalidDigest=invalid;
    deny("sha_tamper",()->P0MicroLab.unpack(invalidDigest));
    invalid=valid.clone();invalid[8]=0;
    byte[] invalidLength=invalid;
    deny("length_tamper",()->P0MicroLab.unpack(invalidLength));
    byte[] truncated=Arrays.copyOf(valid,36);
    deny("truncated",()->P0MicroLab.unpack(truncated));
    byte[] trailing=Arrays.copyOf(valid,valid.length+1);
    deny("trailing_zlib",()->P0MicroLab.unpack(trailing));
    deny("oversized_input",()->P0MicroLab.research(new byte[P0MicroLab.MAX_INPUT+1]));
    byte[] rle=P0MicroLab.pack(new byte[]{65,65,65,65},4);
    byte[] badRle=Arrays.copyOf(rle,rle.length-1);
    deny("bad_rle",()->P0MicroLab.unpack(badRle));
    byte[] badRleZero=rle.clone();badRleZero[P0MicroLab.HEADER_BYTES]=0;
    deny("rle_zero_run",()->P0MicroLab.unpack(badRleZero));
    ok("microbench_no_decoder_cost_claim",P0MicroLab.research(new byte[4096]).summary().contains("Decodergröße ist nicht enthalten"));
    System.out.println("RHODIUM_MAMA_P0_MICROLAB_PASS="+n+"/"+n);
  }
}
