package org.json;
import java.util.HashMap;
import java.util.Map;

/** Minimal CI-only JSON substitute. NOT bundled into the Android APK. */
public final class JSONObject {
  private final Map<String,Object> values=new HashMap<>();
  public JSONObject put(String k,Object v){values.put(k,v);return this;}
  public int getInt(String k){return ((Number)values.get(k)).intValue();}
  public String getString(String k){return (String)values.get(k);}
}
