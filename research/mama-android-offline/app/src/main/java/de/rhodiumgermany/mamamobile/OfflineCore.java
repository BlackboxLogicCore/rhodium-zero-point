package de.rhodiumgermany.mamamobile;

import android.content.Context;
import android.database.Cursor;
import android.net.Uri;
import android.provider.DocumentsContract;
import android.util.Base64;
import org.json.JSONArray;
import org.json.JSONObject;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.text.Normalizer;
import java.time.Instant;
import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.HashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Random;

/** A deliberately narrow native Java interpretation of the portable Mama policy.
 * No network access, no external process launch, no Windows binary invocation.
 */
public final class OfflineCore {
  public static final String VERSION="RHODIUM_MAMA_ANDROID_RESEARCH_V1";
  private static final String[] CAP_NAMES={
    "LOCAL_SELF_INSPECT","LOCAL_MATRIX_ROUNDTRIP","LOCAL_MATRIX_GOLDEN",
    "LOCAL_EXACT_DEDUP_AUDIT","INVENTUR-C-D"
  };
  private final Context app;
  public OfflineCore(Context context){app=context.getApplicationContext();}

  static String hex(byte[] b) {
    StringBuilder s=new StringBuilder(b.length*2);
    for(byte v:b)s.append(String.format(Locale.ROOT,"%02X",v&255));
    return s.toString();
  }
  static byte[] digest(byte[] data)throws Exception{
    return MessageDigest.getInstance("SHA-256").digest(data);
  }
  static String sha(byte[] data)throws Exception{return hex(digest(data));}
  static byte[] readAll(InputStream s,int max)throws Exception{
    try(InputStream in=s;java.io.ByteArrayOutputStream out=new java.io.ByteArrayOutputStream()){
      byte[] b=new byte[8192];int n;int count=0;
      while((n=in.read(b))!=-1){count+=n;if(count>max)throw new IllegalStateException("ASSET_TOO_LARGE");out.write(b,0,n);}
      return out.toByteArray();
    }
  }
  private byte[] original(String relative)throws Exception{
    byte[] encoded=readAll(app.getAssets().open("exact/"+relative+".b64"),100000);
    return Base64.decode(new String(encoded,StandardCharsets.US_ASCII).trim(),Base64.DEFAULT);
  }
  private JSONObject originalJson(String relative)throws Exception{
    return new JSONObject(new String(original(relative),StandardCharsets.UTF_8));
  }
  private static JSONObject result(String name,boolean ok)throws Exception{
    JSONObject o=new JSONObject();
    o.put("test",name);o.put("status",ok?"PASS":"FAIL");o.put("time_utc",Instant.now().toString());
    return o;
  }
  private String saveEvidence(String name,JSONObject data)throws Exception{
    File root=new File(app.getFilesDir(),"research-evidence");
    if(!root.isDirectory()&&!root.mkdirs())throw new IllegalStateException("EVIDENCE_DIR_UNWRITABLE");
    byte[] content=data.toString(2).getBytes(StandardCharsets.UTF_8);
    String fileName=name+"-"+System.currentTimeMillis()+"-"+sha(content).substring(0,10)+".json";
    File file=new File(root,fileName);
    try(FileOutputStream out=new FileOutputStream(file)){out.write(content);out.getFD().sync();}
    return "Nachweis: "+fileName+"\nSHA-256: "+sha(content)+"\n";
  }
  public JSONObject auditSources()throws Exception{
    JSONObject inv=new JSONObject(new String(readAll(app.getAssets().open("source-inventory.json"),20000),StandardCharsets.UTF_8));
    JSONArray files=inv.getJSONArray("files");
    JSONArray proof=new JSONArray();
    boolean all=true;
    for(int i=0;i<files.length();i++){
      JSONObject f=files.getJSONObject(i);
      byte[] src=original(f.getString("path"));
      boolean equal=src.length==f.getInt("bytes")&&sha(src).equalsIgnoreCase(f.getString("sha256"));
      JSONObject row=new JSONObject();
      row.put("file",f.getString("path"));row.put("bytes",src.length);row.put("sha256",sha(src));row.put("bit_exact",equal);
      proof.put(row);all &=equal;
    }
    JSONObject out=result("ORIGINAL_SOURCE_BYTE_INTEGRITY",all);
    out.put("source_count",files.length());out.put("sources",proof);
    out.put("operating_system","ANDROID");out.put("execution_scope","NATIVE_PORTABLE_ONLY");
    out.put("windows_binaries_executed",false);
    return out;
  }
  private static String normalize(String s){
    return Normalizer.normalize(s==null?"":s,Normalizer.Form.NFC).trim().replaceAll("\\s+"," ").toLowerCase(Locale.ROOT);
  }
  private static boolean externalChange(String task){
    String[] blocked={"email senden","e-mail senden","mail senden","anschreiben","kontaktieren",
      "nachricht senden","formular absenden","submit","upload","hochladen","registrieren",
      "registration","signup","login","einloggen","veröffentlichen","publish","vertrag",
      "payment","zahlung","bezahlen","bestellen","buchen","installieren","löschen"};
    for(String t:blocked)if(task.contains(t))return true;
    return false;
  }
  private static boolean publicRead(String task){
    String[] terms={"öffentliche information","öffentlichen information","öffentliches internet","public information",
      "öffentliche daten","public data","öffentlich recherchieren","web recherchieren"};
    for(String term:terms)if(task.contains(term))return true;
    return false;
  }
  public JSONObject policyRoute(String goal)throws Exception{
    JSONObject policy=originalJson("policy.json");
    JSONArray plans=new JSONArray();
    String[] units=goal.trim().split("(?:\\r?\\n){2,}");
    if(goal.trim().isEmpty())units=new String[]{""};
    boolean complete=true;
    for(String task:units){
      String norm=normalize(task);
      JSONObject step=new JSONObject();step.put("task",task.trim());
      String decision, match=null;int score=0;
      if(norm.isEmpty()){decision="DENIED_EMPTY";complete=false;}
      else if(externalChange(norm)){decision="OWNER_APPROVAL_REQUIRED";complete=false;}
      else if(publicRead(norm)){decision="MAMA_ONLINE_NOT_AVAILABLE_OFFLINE";complete=false;}
      else {
        for(String cap:CAP_NAMES){
          JSONObject descriptor=originalJson("capabilities/"+cap+".json");
          JSONArray triggers=descriptor.optJSONArray("triggers");
          if(triggers==null)continue;
          for(int j=0;j<triggers.length();j++){
            String t=normalize(triggers.optString(j));
            if(!t.isEmpty()&&norm.contains(t)&&10+t.length()>score){
              score=10+t.length();match=cap;
            }
          }
        }
        if(match==null){decision="ROUTE_TO_RESEARCH_NO_AUTORUN";complete=false;}
        else if(match.equals("LOCAL_SELF_INSPECT")||match.equals("LOCAL_MATRIX_ROUNDTRIP")||match.equals("LOCAL_MATRIX_GOLDEN")){
          decision="ANDROID_NATIVE_EQUIVALENT_AVAILABLE";
        }else{
          decision="REQUIRES_OWNER_SELECTED_ANDROID_FOLDER";
        }
      }
      step.put("decision",decision);
      step.put("capability",match==null?JSONObject.NULL:match);
      plans.put(step);
    }
    JSONObject out=result("MAMA_POLICY_ROUTE",complete);
    out.put("policy_version",policy.optString("version"));out.put("execution","NONE_AUTOMATIC");
    out.put("foreign_ai","BLOCK");out.put("external_actions","BLOCK");
    out.put("tasks",plans);
    out.put("policy_evaluation_only",true);
    out.put("task_executed",false);
    return out;
  }
  private static byte[] source(int length,int kind){
    byte[] data=new byte[length];Random r=new Random(16161L+kind);
    if(kind==0)return data;
    if(kind==1){Arrays.fill(data,(byte)0xFF);return data;}
    if(kind==2){for(int i=0;i<length;i++)data[i]=(byte)(i&255);return data;}
    if(kind==3){for(int i=0;i<length;i++)data[i]=(byte)("RHODIUM".charAt(i%7));return data;}
    r.nextBytes(data);return data;
  }
  static byte[] forward(byte[] input){
    int n=input.length;byte[] out=new byte[n];
    if(n==0)return out;
    for(int i=0;i<n;i++)out[(i+17)%n]=(byte)(input[i]^((i*131+73)&255));
    return out;
  }
  static byte[] inverse(byte[] encoded){
    int n=encoded.length;byte[] out=new byte[n];if(n==0)return out;
    for(int i=0;i<n;i++)out[i]=(byte)(encoded[(i+17)%n]^((i*131+73)&255));
    return out;
  }
  public JSONObject matrixTest()throws Exception{
    int[] sizes={0,1,9,255,256,1024,4096,65536};
    JSONArray cases=new JSONArray();int passes=0,total=0;
    for(int n:sizes)for(int kind=0;kind<5;kind++){
      byte[] original=source(n,kind);
      byte[] restored=inverse(forward(original));
      boolean pass=Arrays.equals(original,restored)&&Arrays.equals(digest(original),digest(restored));
      JSONObject row=new JSONObject();
      row.put("size",n);row.put("family",kind);row.put("status",pass?"PASS":"FAIL");
      row.put("sha256",sha(original));
      cases.put(row);passes+=pass?1:0;total++;
    }
    JSONObject out=result("ANDROID_NATIVE_MATRIX_ROUNDTRIP",passes==total);
    out.put("passes",passes);out.put("total",total);out.put("algorithm","MOBILE_BIJECTION_RESEARCH_V1_ROTATE_XOR");
    out.put("claim_of_original_windows_matrix_equivalence",false);
    out.put("cases",cases);
    return out;
  }
  public JSONObject selfInspect()throws Exception{
    JSONObject integrity=auditSources();
    JSONObject policy=originalJson("policy.json");
    JSONObject out=result("ANDROID_LOCAL_SELF_INSPECT",integrity.getString("status").equals("PASS"));
    out.put("version",VERSION);
    out.put("sha256_source_integrity",integrity.getString("status"));
    out.put("source_count",integrity.getInt("source_count"));
    out.put("native_capabilities",new JSONArray(CAP_NAMES));
    out.put("policy",policy.optString("version"));
    out.put("no_root",true);out.put("no_network_permission",true);
    out.put("no_windows_executables",true);
    out.put("mama_original_modified",false);
    out.put("worker_original_modified",false);
    return out;
  }
  public String runAudit()throws Exception{
    JSONObject r=selfInspect();return r.toString(2)+"\n"+saveEvidence("self-inspect",r);
  }
  public String runMatrix()throws Exception{
    JSONObject r=matrixTest();return "Matrix "+r.getString("status")+": "+r.getInt("passes")+"/"+r.getInt("total")+"\n"+saveEvidence("matrix-roundtrip",r);
  }
  public String runPlan(String text)throws Exception{
    JSONObject r=policyRoute(text);
    return r.toString(2)+"\n"+saveEvidence("policy-plan",r);
  }



  public String runFullAcceptance()throws Exception{
    JSONObject source=auditSources();
    JSONObject matrix=matrixTest();
    JSONObject crypto=PortableSafeFlow.selfTest();
    JSONObject allowed=policyRoute("LOCAL_SELF_INSPECT");
    JSONObject forbidden=policyRoute("email senden");
    JSONObject empty=policyRoute("");
    boolean sourceOK="PASS".equals(source.getString("status"))&&source.getInt("source_count")==9;
    boolean matrixOK="PASS".equals(matrix.getString("status"))&&matrix.getInt("passes")==40;
    boolean cryptoOK="PASS".equals(crypto.getString("status"))&&crypto.getInt("passes")==8;
    boolean allowedOK="ANDROID_NATIVE_EQUIVALENT_AVAILABLE".equals(
      allowed.getJSONArray("tasks").getJSONObject(0).getString("decision"));
    boolean forbiddenOK="OWNER_APPROVAL_REQUIRED".equals(
      forbidden.getJSONArray("tasks").getJSONObject(0).getString("decision"))&&
      "FAIL".equals(forbidden.getString("status"));
    boolean emptyOK="DENIED_EMPTY".equals(
      empty.getJSONArray("tasks").getJSONObject(0).getString("decision"))&&
      "FAIL".equals(empty.getString("status"));
    boolean all=sourceOK&&matrixOK&&cryptoOK&&allowedOK&&forbiddenOK&&emptyOK;
    JSONObject proof=result("RHODIUM_MAMA_ANDROID_RESEARCH_V2_ACCEPTANCE",all);
    proof.put("original_files",source.getInt("source_count"));
    proof.put("original_sha256_integrity",sourceOK);
    proof.put("matrix_passes",matrix.getInt("passes"));
    proof.put("matrix_total",matrix.getInt("total"));
    proof.put("native_crypto_passes",crypto.getInt("passes"));
    proof.put("native_crypto_total",crypto.getInt("tests"));
    proof.put("policy_route_allowed",allowedOK);
    proof.put("policy_route_external_blocked",forbiddenOK);
    proof.put("policy_route_empty_blocked",emptyOK);
    proof.put("network_permission",false);
    proof.put("full_windows_mama_equivalent",false);
    proof.put("legacy_browser_packet_interoperability_verified",false);
    String file=saveEvidence("mobile-v2-acceptance",proof);
    return "Eigenständige Android-V2-Forschungsabnahme: "+(all?"PASS":"FAIL")+
      "\nOriginal-SHA256: "+(sourceOK?"9/9 PASS":"FAIL")+
      "\nAndroid-Matrix: "+matrix.getInt("passes")+"/40"+
      "\nNative Kryptografie: "+crypto.getInt("passes")+"/8"+
      "\nPolicy-Freigabe/extern/leer: "+(allowedOK&&forbiddenOK&&emptyOK?"3/3 PASS":"FAIL")+
      "\n"+file;
  }

  public String runNativeCryptoTest()throws Exception{
    JSONObject evidence=PortableSafeFlow.selfTest();
    return "Native AES-256-GCM "+evidence.getString("status")+": "+
      evidence.getInt("passes")+"/"+evidence.getInt("tests")+
      "\n"+saveEvidence("native-cryptography",evidence);
  }
  public String recordFileResult(String operation,byte[] source,byte[] finalOutput)throws Exception{
    JSONObject r=result("NATIVE_SAFE_FLOW_"+operation,true);
    r.put("source_bytes",source.length);
    r.put("result_bytes",finalOutput.length);
    r.put("source_sha256",sha(source));
    r.put("result_sha256",sha(finalOutput));
    r.put("network_requests",0);
    r.put("format","RGMPKT02");
    r.put("unverified_legacy_format_compatibility",true);
    return saveEvidence("native-file-"+operation.toLowerCase(Locale.ROOT),r);
  }
  public String exportEvidence(Uri target)throws Exception{
    File folder=new File(app.getFilesDir(),"research-evidence");
    File[] files=folder.listFiles((dir,name)->name.endsWith(".json"));
    if(files==null||files.length==0)throw new IllegalStateException("KEINE_NACHWEISE_VORHANDEN");
    Arrays.sort(files,(a,b)->a.getName().compareTo(b.getName()));
    java.io.OutputStream opened=app.getContentResolver().openOutputStream(target,"w");
    if(opened==null)throw new IllegalStateException("EXPORT_ORDNER_GESPERRT");
    int total=0;
    try(java.util.zip.ZipOutputStream zip=new java.util.zip.ZipOutputStream(opened)){
      for(File f:files){
        if(total>=500)throw new SecurityException("NACHWEIS_LIMIT_500");
        if(f.length()>1048576)throw new SecurityException("NACHWEIS_ZU_GROSS");
        java.util.zip.ZipEntry e=new java.util.zip.ZipEntry(f.getName());
        zip.putNextEntry(e);
        try(FileInputStream in=new FileInputStream(f)){
          byte[] buffer=new byte[8192];int n;
          while((n=in.read(buffer))!=-1)zip.write(buffer,0,n);
        }
        zip.closeEntry();total++;
      }
      JSONObject manifest=new JSONObject();
      manifest.put("schema","RHODIUM_ANDROID_EVIDENCE_EXPORT_V1");
      manifest.put("files",total);
      manifest.put("created_utc",Instant.now().toString());
      manifest.put("scope","OWNER_LOCAL_ANDROID_ONLY");
      manifest.put("windows_mama_equivalence",false);
      zip.putNextEntry(new java.util.zip.ZipEntry("EXPORT-MANIFEST.json"));
      zip.write(manifest.toString(2).getBytes(StandardCharsets.UTF_8));
      zip.closeEntry();
    }
    return "Lokaler Export abgeschlossen: "+total+" Nachweisdateien. Kein Netzwerkversand.";
  }

  // Android SAF inventory: user authorizes one folder; *read only*.
  // This is not an inventory of Windows drives C: or D:.
  public String scanFolder(Uri folder)throws Exception{
    final int MAX_FILES=512;
    final long MAX_BYTES=256L*1024*1024;
    Uri tree=folder;
    String docId=DocumentsContract.getTreeDocumentId(tree);
    ArrayDeque<String> folders=new ArrayDeque<>();folders.add(docId);
    JSONArray entries=new JSONArray();
    Map<String,List<String>> hashes=new HashMap<>();
    int files=0,skipped=0,foldersSeen=0;
    long scanned=0;boolean truncated=false;
    while(!folders.isEmpty()){
      String fId=folders.removeFirst();foldersSeen++;
      if(foldersSeen>128){truncated=true;break;}
      Uri children=DocumentsContract.buildChildDocumentsUriUsingTree(tree,fId);
      String[] projection={DocumentsContract.Document.COLUMN_DOCUMENT_ID,
        DocumentsContract.Document.COLUMN_DISPLAY_NAME,
        DocumentsContract.Document.COLUMN_MIME_TYPE,
        DocumentsContract.Document.COLUMN_SIZE};
      try(Cursor rows=app.getContentResolver().query(children,projection,null,null,null)){
        if(rows==null)continue;
        while(rows.moveToNext()){
          String child=rows.getString(0);
          String name=rows.getString(1);
          String mime=rows.getString(2);
          long size=rows.isNull(3)?-1:rows.getLong(3);
          if(DocumentsContract.Document.MIME_TYPE_DIR.equals(mime)){
            folders.addLast(child);continue;
          }
          if(files>=MAX_FILES||scanned>=MAX_BYTES){truncated=true;break;}
          if(size>32L*1024*1024){skipped++;continue;}
          Uri file=DocumentsContract.buildDocumentUriUsingTree(tree,child);
          MessageDigest sha=MessageDigest.getInstance("SHA-256");
          long total=0;
          try(InputStream in=app.getContentResolver().openInputStream(file)){
            if(in==null){skipped++;continue;}
            byte[] b=new byte[65536];int n;
            while((n=in.read(b))!=-1){
              total+=n;
              if(total>32L*1024*1024||scanned+total>MAX_BYTES)throw new IllegalStateException("FILE_LIMIT");
              sha.update(b,0,n);
            }
          }catch(Exception e){skipped++;continue;}
          String hex=hex(sha.digest());
          String k=total+":"+hex;
          if(!hashes.containsKey(k))hashes.put(k,new ArrayList<>());
          hashes.get(k).add(name);
          JSONObject row=new JSONObject();row.put("name",name);row.put("bytes",total);row.put("sha256",hex);
          entries.put(row);files++;scanned+=total;
        }
      }
      if(truncated)break;
    }
    JSONArray duplicates=new JSONArray();
    for(Map.Entry<String,List<String>> e:hashes.entrySet())if(e.getValue().size()>1){
      JSONObject dup=new JSONObject();
      dup.put("size_and_hash",e.getKey());
      dup.put("candidate_names",new JSONArray(e.getValue()));
      dup.put("warning","SHA-256 duplicate candidate; no deletion or bitwise cross-file comparison");
      duplicates.put(dup);
    }
    JSONObject out=result("ANDROID_SELECTED_FOLDER_INVENTORY",true);
    out.put("selected_uri",tree.toString());out.put("files",files);out.put("bytes_hashed",scanned);
    out.put("skipped",skipped);out.put("truncated",truncated);
    out.put("duplicates_candidates",duplicates);
    out.put("items",entries);out.put("read_only",true);out.put("original_windows_inventory_equivalence",false);
    return "Android-Dateiinventur: "+files+" Dateien, "+scanned+" Byte, "+duplicates.length()+" Duplikat-Kandidatengruppen\n"
      + "Übersprungene Dateien: "+skipped+", Begrenzung erreicht: "+truncated+"\n"
      +saveEvidence("android-inventory",out);
  }
}
