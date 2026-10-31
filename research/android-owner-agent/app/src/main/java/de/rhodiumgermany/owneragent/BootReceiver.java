package de.rhodiumgermany.owneragent;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.os.Build;

// Restore the owner-enabled, private outbound heartbeat after a device reboot.
// Android may defer background service starts; never bypass battery/security policy.
public final class BootReceiver extends BroadcastReceiver {
  @Override public void onReceive(Context context,Intent intent){
    if(!Intent.ACTION_BOOT_COMPLETED.equals(intent.getAction()))return;
    if(!context.getSharedPreferences("agent",0).getBoolean("enabled",false))return;
    if(!HeartbeatService.hasSecret(context))return;
    try{
      Intent service=new Intent(context,HeartbeatService.class);
      if(Build.VERSION.SDK_INT>=26)context.startForegroundService(service);
      else context.startService(service);
    }catch(Exception ignored){ /* Android permission policy may require user reactivation */ }
  }
}
