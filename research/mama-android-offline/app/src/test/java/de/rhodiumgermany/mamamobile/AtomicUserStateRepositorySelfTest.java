package de.rhodiumgermany.mamamobile;

import java.io.IOException;
import java.lang.reflect.*;
import java.nio.file.*;
import java.util.Arrays;

/** Real temporary filesystem, controlled public data, no Android/device claims. */
public final class AtomicUserStateRepositorySelfTest {
  static Class<?> api; static int checks;
  interface Action { void run() throws Exception; }
  static void ok(String n, boolean b){if(!b)throw new AssertionError(n);checks++;}
  static void rejects(String n,Action a)throws Exception{boolean b=false;try{a.run();}catch(IOException e){b=true;}ok(n,b);}
  static Object call(Object o,String method,Class<?>[] types,Object... args)throws Exception{
    try{return o.getClass().getMethod(method,types).invoke(o,args);}
    catch(InvocationTargetException e){throw (Exception)e.getCause();}
  }
  static Object repo(Path p)throws Exception{return api.getConstructor(Path.class).newInstance(p);}
  static Object load(Object r)throws Exception{return call(r,"load",new Class<?>[0]);}
  static String id(Object s)throws Exception{return (String)call(s,"digest",new Class<?>[0]);}
  static byte[] bytes(Object s,String part)throws Exception{return (byte[])call(s,part,new Class<?>[0]);}
  static Object replace(Object r,String id,byte[] c,byte[] k)throws Exception{
    return call(r,"replace",new Class<?>[]{String.class,byte[].class,byte[].class},id,c,k);
  }
  public static void main(String[] args)throws Exception{
    try{api=Class.forName("de.rhodiumgermany.mamamobile.AtomicUserStateRepository");}
    catch(ClassNotFoundException e){throw new AssertionError("shared atomic state repository is not implemented");}
    if(args.length==3&&args[0].equals("reopen")){
      if(!id(load(repo(Path.of(args[1])))).equals(args[2]))throw new AssertionError("fresh JVM pair digest mismatch");
      System.out.println("PASS_FRESH_JVM_PAIR");return;
    }
    if(args.length==5&&args[0].equals("writer")){
      try{replace(repo(Path.of(args[1])),args[2],Files.readAllBytes(Path.of(args[3])),Files.readAllBytes(Path.of(args[4])));}
      catch(IOException e){if("STATE_STALE_WRITER".equals(e.getMessage())){System.out.println("EXPECTED_STALE_WRITER");System.exit(2);}throw e;}
      System.out.println("PASS_PROCESS_WRITER");return;
    }
    Path root=Files.createTempDirectory("rhodium-pair-fixture-");Object r=repo(root);
    ChatMemoryIndex chat=new ChatMemoryIndex();String thread=chat.createThread().id;chat.append(thread,"user","PUBLIC FIXTURE eins");
    LocalKnowledgeIndex knowledge=new LocalKnowledgeIndex();knowledge.importText("Fixture",new byte[]{65,66,67});
    byte[] c=chat.serialize(),k=knowledge.serialize();
    rejects("absent state is not silently empty",()->load(r));
    Object first=call(r,"initialize",new Class<?>[]{byte[].class,byte[].class},c,k);
    ok("initial chat exact",Arrays.equals(c,bytes(load(r),"chatBytes")));
    ok("initial knowledge exact",Arrays.equals(k,bytes(load(r),"knowledgeBytes")));
    rejects("initialization cannot overwrite",()->call(r,"initialize",new Class<?>[]{byte[].class,byte[].class},c,k));
    byte[] exposed=bytes(first,"chatBytes");exposed[0]^=1;
    ok("snapshot defensive",Arrays.equals(c,bytes(first,"chatBytes")));
    chat.append(thread,"mama","PUBLIC FIXTURE zwei");knowledge.importText("Zwei",new byte[]{68,69});
    byte[] c2=chat.serialize(),k2=knowledge.serialize();Object second=replace(r,id(first),c2,k2);
    Object fresh=load(repo(root));
    ok("fresh repository sees pair",Arrays.equals(c2,bytes(fresh,"chatBytes"))&&Arrays.equals(k2,bytes(fresh,"knowledgeBytes")));
    rejects("stale writer rejected across instances",()->replace(repo(root),id(first),c,k));
    ok("stale write preserves both",id(load(r)).equals(id(second)));
    rejects("invalid knowledge cannot partly update chat",()->replace(r,id(second),c,new byte[]{0}));
    ok("invalid input preserves pair",id(load(r)).equals(id(second)));
    call(r,"rollback",new Class<?>[]{String.class},id(second));
    ok("rollback chat exact",Arrays.equals(c,bytes(load(r),"chatBytes")));
    ok("rollback knowledge exact",Arrays.equals(k,bytes(load(r),"knowledgeBytes")));
    call(r,"rollback",new Class<?>[]{String.class},id(first));
    ok("rollback keeps replaced pair recoverable",id(load(r)).equals(id(second)));
    char[] phrase="PUBLIC-FIXTURE-ONLY-recovery".toCharArray();
    byte[] encrypted=(byte[])call(r,"exportArchive",new Class<?>[]{char[].class},phrase);
    byte[] before=Files.readAllBytes(root.resolve("active-state.bin"));
    rejects("wrong phrase cannot activate",()->call(r,"importArchive",new Class<?>[]{String.class,byte[].class,char[].class},id(second),encrypted,"WRONG-PUBLIC-FIXTURE".toCharArray()));
    ok("failed import active byte identical",Arrays.equals(before,Files.readAllBytes(root.resolve("active-state.bin"))));
    replace(r,id(second),c,k);
    call(r,"importArchive",new Class<?>[]{String.class,byte[].class,char[].class},id(first),encrypted,phrase);
    ok("archive activates both exact bytes",id(load(r)).equals(id(second)));
    for(int run=0;run<2;run++){
      Path target=Files.createTempDirectory("rhodium-pair-restore-");Object dest=repo(target);
      Object initial=call(dest,"initialize",new Class<?>[]{byte[].class,byte[].class},c,k);
      Object restored=call(dest,"importArchive",new Class<?>[]{String.class,byte[].class,char[].class},id(initial),encrypted,phrase);
      ok("independent repository restore bytes "+run,Arrays.equals(c2,bytes(restored,"chatBytes"))&&Arrays.equals(k2,bytes(restored,"knowledgeBytes")));
      Process child=new ProcessBuilder(Path.of(System.getProperty("java.home"),"bin","java").toString(),"-cp",System.getProperty("java.class.path"),
          AtomicUserStateRepositorySelfTest.class.getName(),"reopen",target.toString(),id(second)).inheritIO().start();
      ok("fresh JVM reopen "+run,child.waitFor()==0);
    }
    byte[] safe=Files.readAllBytes(root.resolve("active-state.bin"));
    Path previous=root.resolve("previous-state.bin"),held=root.resolve("held-previous.bin");Files.move(previous,held);Files.createDirectory(previous);
    rejects("previous storage failure aborts active commit",()->replace(r,id(second),c,k));
    ok("failed previous write preserves active bytes",Arrays.equals(safe,Files.readAllBytes(root.resolve("active-state.bin"))));
    Files.delete(previous);Files.move(held,previous);
    Path competing=Files.createTempDirectory("rhodium-pair-writers-");Object cr=repo(competing);
    Object ci=call(cr,"initialize",new Class<?>[]{byte[].class,byte[].class},c,k);
    Path cp=competing.resolve("fixture-chat.bin"),kp=competing.resolve("fixture-knowledge.bin");Files.write(cp,c2);Files.write(kp,k2);
    String[] command={Path.of(System.getProperty("java.home"),"bin","java").toString(),"-cp",System.getProperty("java.class.path"),
      AtomicUserStateRepositorySelfTest.class.getName(),"writer",competing.toString(),id(ci),cp.toString(),kp.toString()};
    Process w1=new ProcessBuilder(command).inheritIO().start(),w2=new ProcessBuilder(command).inheritIO().start();
    int e1=w1.waitFor(),e2=w2.waitFor();
    ok("two processes exactly one commit",(e1==0&&e2==2)||(e1==2&&e2==0));
    ok("concurrent commit pair exact",id(load(cr)).equals(id(second)));
    Files.delete(competing.resolve("active-state.bin"));byte[] preserved=Files.readAllBytes(competing.resolve("previous-state.bin"));
    rejects("partial initialization not reset",()->call(cr,"initialize",new Class<?>[]{byte[].class,byte[].class},c,k));
    ok("partial previous state retained",Arrays.equals(preserved,Files.readAllBytes(competing.resolve("previous-state.bin"))));
    ok("recovery preview pins previous pair",id(ci).equals(call(cr,"missingRecoveryDigest",new Class<?>[0])));
    rejects("recovery requires exact previous digest",()->call(cr,"recoverMissing",new Class<?>[]{String.class},"wrong"));
    call(cr,"recoverMissing",new Class<?>[]{String.class},id(ci));
    ok("explicit recovery restores whole previous pair",id(load(cr)).equals(id(ci)));
    rejects("recovery preview refuses existing active state",()->call(cr,"missingRecoveryDigest",new Class<?>[0]));
    rejects("recovery cannot replace an existing active state",()->call(cr,"recoverMissing",new Class<?>[]{String.class},id(ci)));
    byte[] prior=Files.readAllBytes(root.resolve("previous-state.bin"));
    Files.write(root.resolve("active-state.bin"),new byte[]{1,2,3});
    rejects("torn active rejected without reset",()->load(r));
    rejects("recovery preview refuses corrupt active state",()->call(r,"missingRecoveryDigest",new Class<?>[0]));
    rejects("corrupt active not overwritten",()->replace(r,id(second),c,k));
    ok("previous retained after corruption",Arrays.equals(prior,Files.readAllBytes(root.resolve("previous-state.bin"))));
    ok("corrupt original retained",Files.size(root.resolve("active-state.bin"))==3);
    Files.write(root.resolve("active-state.bin"),before);
    byte[] trailing=Arrays.copyOf(before,before.length+1);Files.write(root.resolve("active-state.bin"),trailing);
    rejects("trailing bytes rejected",()->load(r));
    Files.write(root.resolve("active-state.bin"),before);before[before.length/2]^=1;Files.write(root.resolve("active-state.bin"),before);
    rejects("checksum catches corruption",()->load(r));
    Files.write(root.resolve("active-state.bin"),safe);
    Files.write(root.resolve("expected-chat.bin"),c2);Files.write(root.resolve("expected-knowledge.bin"),k2);
    System.out.println("PASS "+checks+"/"+checks+" REAL_FILESYSTEM_CONTROLLED_FIXTURES_ONLY root="+root);
  }
}
