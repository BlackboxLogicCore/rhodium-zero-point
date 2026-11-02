package de.rhodiumgermany.mamamobile;
import java.io.IOException;
import java.lang.reflect.*;
import java.nio.file.*;
import java.util.Arrays;

/** Controlled temporary legacy files only; never opens installed app data. */
public final class LegacyStateMigrationSelfTest {
  static Class<?> api;static int checks;
  interface Action{void run()throws Exception;}
  static void ok(String n,boolean b){if(!b)throw new AssertionError(n);checks++;}
  static void rejects(String n,Action a)throws Exception{boolean b=false;try{a.run();}catch(IOException e){b=true;}ok(n,b);}
  static AtomicUserStateRepository open(Path root)throws Exception{
    try{return (AtomicUserStateRepository)api.getMethod("open",Path.class).invoke(null,root);}
    catch(InvocationTargetException e){throw (Exception)e.getCause();}
  }
  static Path file(Path root,String name,byte[] data)throws Exception{
    Path p=root.resolve(name);Files.createDirectories(p.getParent());Files.write(p,data);return p;
  }
  public static void main(String[] args)throws Exception{
    try{api=Class.forName("de.rhodiumgermany.mamamobile.LegacyStateMigration");}
    catch(ClassNotFoundException e){throw new AssertionError("lossless legacy migration not implemented");}
    ChatMemoryIndex chat=new ChatMemoryIndex();chat.append(chat.createThread().id,"user","PUBLIC LEGACY FIXTURE");
    LocalKnowledgeIndex knowledge=new LocalKnowledgeIndex();knowledge.importText("Fixture",new byte[]{65,66});
    byte[] c=chat.serialize(),k=knowledge.serialize();
    Path root=Files.createTempDirectory("rhodium-legacy-fixture-");
    Path cf=file(root,"private-chat/rhodium-chat-ledger.bin",c),kf=file(root,"private-knowledge/rhodium-sources.bin",k);
    AtomicUserStateRepository repo=open(root);AtomicUserStateRepository.Snapshot s=repo.load();
    ok("chat migrated exact",Arrays.equals(c,s.chatBytes()));ok("knowledge migrated exact",Arrays.equals(k,s.knowledgeBytes()));
    ok("originals unchanged",Arrays.equals(c,Files.readAllBytes(cf))&&Arrays.equals(k,Files.readAllBytes(kf)));
    Path backup=root.resolve("shared-user-state-v1/legacy-preserved-v1");
    ok("backup chat exact",Arrays.equals(c,Files.readAllBytes(backup.resolve("chat-base.bin"))));
    ok("backup knowledge exact",Arrays.equals(k,Files.readAllBytes(backup.resolve("knowledge-base.bin"))));
    ok("manifest retained",Files.isRegularFile(backup.resolve("LEGACY-MANIFEST.json")));
    chat.append(chat.latest().id,"mama","New shared state");byte[] newer=chat.serialize();
    repo.replace(s.digest(),newer,k);file(root,"private-chat/rhodium-chat-ledger.bin",new byte[]{0});
    ok("restart never remigrates old store",Arrays.equals(newer,open(root).load().chatBytes()));
    Path bakRoot=Files.createTempDirectory("rhodium-legacy-bak-");
    file(bakRoot,"private-chat/rhodium-chat-ledger.bin",new byte[]{0});file(bakRoot,"private-chat/rhodium-chat-ledger.bin.bak",c);
    file(bakRoot,"private-chat/rhodium-chat-ledger.bin.new",new byte[]{1,2});file(bakRoot,"private-knowledge/rhodium-sources.bin",k);
    ok("AtomicFile backup wins without rename",Arrays.equals(c,open(bakRoot).load().chatBytes()));
    ok("invalid base preserved",Files.size(bakRoot.resolve("private-chat/rhodium-chat-ledger.bin"))==1);
    ok("pending file backed up",Arrays.equals(new byte[]{1,2},Files.readAllBytes(bakRoot.resolve("shared-user-state-v1/legacy-preserved-v1/chat-new.bin"))));
    Path corrupt=Files.createTempDirectory("rhodium-legacy-corrupt-");file(corrupt,"private-chat/rhodium-chat-ledger.bin",c);
    Path bad=file(corrupt,"private-knowledge/rhodium-sources.bin",new byte[]{0});
    rejects("invalid knowledge prevents whole migration",()->open(corrupt));
    ok("no partial active state",!Files.exists(corrupt.resolve("shared-user-state-v1/active-state.bin")));
    ok("invalid original unchanged",Files.size(bad)==1);
    Path interrupted=Files.createTempDirectory("rhodium-legacy-pending-");file(interrupted,"private-chat/rhodium-chat-ledger.bin.new",c);
    rejects("pending-only legacy is not empty",()->open(interrupted));
    Path fresh=Files.createTempDirectory("rhodium-legacy-fresh-");AtomicUserStateRepository.Snapshot empty=open(fresh).load();
    ok("explicit absent legacy initializes empty pair",ChatMemoryIndex.deserialize(empty.chatBytes()).threadCount()==0&&LocalKnowledgeIndex.deserialize(empty.knowledgeBytes()).sourceCount()==0);
    Path conflict=Files.createTempDirectory("rhodium-legacy-conflict-");file(conflict,"private-chat/rhodium-chat-ledger.bin",c);
    Path old=file(conflict,"shared-user-state-v1/legacy-preserved-v1/chat-base.bin",new byte[]{9});
    rejects("conflicting preserved copy never overwritten",()->open(conflict));ok("preserved copy retained",Files.readAllBytes(old)[0]==9);
    ok("conflict cannot activate",!Files.exists(conflict.resolve("shared-user-state-v1/active-state.bin")));
    Path shared=root.resolve("shared-user-state-v1/active-state.bin");Files.write(shared,new byte[]{3});
    rejects("corrupt shared state never falls back to legacy",()->open(root));ok("corrupt shared retained",Files.size(shared)==1);
    System.out.println("PASS "+checks+"/"+checks+" CONTROLLED_LEGACY_FILES_ONLY root="+bakRoot);
  }
}
