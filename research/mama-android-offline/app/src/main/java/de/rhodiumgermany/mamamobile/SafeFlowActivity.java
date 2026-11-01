package de.rhodiumgermany.mamamobile;

import android.app.Activity;
import android.content.Intent;
import android.net.Uri;
import android.os.Bundle;
import android.webkit.WebChromeClient;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.webkit.JavascriptInterface;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.ValueCallback;
import android.webkit.WebSettings;
import android.util.Base64;
import android.widget.Toast;
import java.io.FileOutputStream;
import java.io.OutputStream;
import java.io.ByteArrayInputStream;
import java.nio.charset.StandardCharsets;
import java.util.Arrays;

/** Native, local-only offline WebView for the exact owner-supplied SafeFlow HTML.
 * No remote content, no external JS, no HTTP permission. File exports require SAF.
 */
public final class SafeFlowActivity extends Activity {
  private static final int PICK_INPUT=17891, SAVE_OUTPUT=17892;
  private static final int MAX_EXPORT_BYTES=26*1024*1024;
  private WebView web;
  private ValueCallback<Uri[]> chooser;
  private byte[] pending;
  private String pendingName;
  private volatile boolean busyExport=false;

  @Override public void onCreate(Bundle state){
    super.onCreate(state);
    try{
      byte[] raw=OfflineCore.readAll(getAssets().open("local-safeflow.html.b64"),30000);
      byte[] htmlBytes=Base64.decode(new String(raw,StandardCharsets.US_ASCII).trim(),Base64.DEFAULT);
      String expected="E401905BA622791E0F4E3A5A84BFBE84608DEA41D81F8E220D3023DE66EE4825";
      if(!OfflineCore.sha(htmlBytes).equalsIgnoreCase(expected))
        throw new SecurityException("SAFEFLOW_ORIGINAL_SHA256_MISMATCH");
      String html=new String(htmlBytes,StandardCharsets.UTF_8);
      String target="function save(file){let url=URL.createObjectURL(file),link=document.createElement('a');link.href=url;link.download=file.name;document.body.append(link);link.click();link.remove();setTimeout(()=>URL.revokeObjectURL(url),45000);}";
      String replacement="async function save(file){try{"+
        "if(file.size>25165824)throw Error('Lokale Datei zu gross');"+
        "const raw=new Uint8Array(await file.arrayBuffer());let b='';"+
        "for(let i=0;i<raw.length;i+=16384){b+=String.fromCharCode.apply(null,raw.subarray(i,i+16384));}"+
        "AndroidSave.exportFile(file.name,btoa(b));"+
        "}catch(e){alert('Sichern fehlgeschlagen: '+e.message);}}";
      if(!html.contains(target))throw new SecurityException("SAFEFLOW_SAVE_PATCH_UNEXPECTED");
      html=html.replace(target,replacement);
      String csp="<meta http-equiv=\"Content-Security-Policy\" "+
        "content=\"default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; "+
        "img-src data: blob:; connect-src 'none'; form-action 'none'; base-uri 'none';\">";
      html=html.replace("<head>","<head>"+csp);
      web=new WebView(this);
      WebSettings settings=web.getSettings();
      settings.setJavaScriptEnabled(true);
      settings.setDomStorageEnabled(false);
      settings.setAllowFileAccess(false);
      settings.setAllowContentAccess(true); // for files the owner explicitly picks
      settings.setBlockNetworkLoads(true);
      settings.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);
      web.setWebViewClient(new WebViewClient(){
        @Override public boolean shouldOverrideUrlLoading(WebView view,WebResourceRequest request){
          return true; // No navigation off the fixed local document.
        }
        @Override public WebResourceResponse shouldInterceptRequest(WebView view,WebResourceRequest request){
          return new WebResourceResponse("text/plain","utf-8",403,
            "Blocked",java.util.Collections.emptyMap(),
            new ByteArrayInputStream(new byte[0]));
        }
      });
      web.setWebChromeClient(new WebChromeClient(){
        @Override public boolean onShowFileChooser(WebView view,ValueCallback<Uri[]> cb,FileChooserParams params){
          if(chooser!=null)chooser.onReceiveValue(null);
          chooser=cb;
          try{
            Intent intent=params.createIntent();
            startActivityForResult(intent,PICK_INPUT);
            return true;
          }catch(Exception ex){
            chooser=null;cb.onReceiveValue(null);
            Toast.makeText(SafeFlowActivity.this,"Dateiauswahl nicht verfügbar",Toast.LENGTH_LONG).show();
            return false;
          }
        }
      });
      web.addJavascriptInterface(new Object(){
        @JavascriptInterface public void exportFile(String name,String base64){
          try{
            if(base64==null||base64.length()>36000000)throw new IllegalArgumentException("EXPORT_SIZE_LIMIT");
            byte[] decoded=Base64.decode(base64,Base64.DEFAULT);
            if(decoded.length>MAX_EXPORT_BYTES)throw new IllegalArgumentException("EXPORT_TOO_LARGE");
            synchronized(SafeFlowActivity.this){
              if(busyExport)throw new IllegalStateException("EXPORT_PENDING");
              busyExport=true;pending=decoded;
              pendingName=cleanName(name);
            }
            runOnUiThread(()->{
              try{
                Intent save=new Intent(Intent.ACTION_CREATE_DOCUMENT);
                save.addCategory(Intent.CATEGORY_OPENABLE);
                save.setType("application/octet-stream");
                save.putExtra(Intent.EXTRA_TITLE,pendingName);
                startActivityForResult(save,SAVE_OUTPUT);
              }catch(Exception ex){wipe();Toast.makeText(SafeFlowActivity.this,"Speichern nicht verfügbar",Toast.LENGTH_LONG).show();}
            });
          }catch(Exception ex){
            runOnUiThread(()->Toast.makeText(SafeFlowActivity.this,
              "Export blockiert: "+ex.getClass().getSimpleName(),Toast.LENGTH_LONG).show());
          }
        }
      },"AndroidSave");
      setContentView(web);
      web.loadDataWithBaseURL("https://rhodium.private.invalid/",html,"text/html","UTF-8",null);
      Arrays.fill(htmlBytes,(byte)0);
    }catch(Exception ex){
      android.widget.TextView err=new android.widget.TextView(this);
      err.setText("SafeFlow-Integritätsprüfung blockiert: "+ex.getClass().getSimpleName());
      setContentView(err);
    }
  }
  private static String cleanName(String raw){
    String s=raw==null?"Rhodium-Paket.rhdm":raw.replaceAll("[^A-Za-z0-9._-]","_");
    if(s.length()>100)s=s.substring(s.length()-100);
    if(s.isEmpty()||s.equals(".")||s.equals(".."))s="Rhodium-Paket.rhdm";
    return s;
  }
  private synchronized void wipe(){
    if(pending!=null)Arrays.fill(pending,(byte)0);
    pending=null;pendingName=null;busyExport=false;
  }
  @Override protected void onActivityResult(int request,int result,Intent data){
    super.onActivityResult(request,result,data);
    if(request==PICK_INPUT){
      if(chooser!=null){chooser.onReceiveValue(WebChromeClient.FileChooserParams.parseResult(result,data));chooser=null;}
      return;
    }
    if(request==SAVE_OUTPUT){
      try{
        if(result==RESULT_OK&&data!=null&&data.getData()!=null&&pending!=null){
          try(OutputStream out=getContentResolver().openOutputStream(data.getData(),"w")){
            if(out==null)throw new IllegalStateException("NO_OUTPUT_STREAM");
            out.write(pending);out.flush();
          }
          Toast.makeText(this,"Rhodium-Datei lokal gespeichert",Toast.LENGTH_SHORT).show();
        }
      }catch(Exception e){Toast.makeText(this,"Speichern fehlgeschlagen: "+e.getClass().getSimpleName(),Toast.LENGTH_LONG).show();}
      finally{wipe();}
    }
  }
  @Override protected void onDestroy(){
    wipe();if(chooser!=null){chooser.onReceiveValue(null);chooser=null;}
    if(web!=null){web.removeJavascriptInterface("AndroidSave");web.destroy();}
    super.onDestroy();
  }
}
