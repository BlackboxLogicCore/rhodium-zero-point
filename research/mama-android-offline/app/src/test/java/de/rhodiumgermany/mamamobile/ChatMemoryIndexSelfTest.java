package de.rhodiumgermany.mamamobile;

import java.io.IOException;
import java.util.Arrays;
import java.util.List;

/** Dependency-free owner-memory checks; no Android device or Internet required. */
public final class ChatMemoryIndexSelfTest {
  private static int passed=0;
  private static void ok(String name,boolean result){
    if(!result)throw new AssertionError("FAILED "+name);
    passed++;
  }
  private static void rejects(String name,Runnable run){
    boolean failed=false;
    try{run.run();}catch(IllegalArgumentException|IllegalStateException expected){failed=true;}
    ok(name,failed);
  }
  public static void main(String[] args)throws Exception{
    ChatMemoryIndex memory=new ChatMemoryIndex();
    ok("empty_threads",memory.threadCount()==0);
    ok("empty_count",memory.messageCount()==0);
    ok("empty_latest",memory.latest()==null);
    ChatMemoryIndex.Conversation first=memory.createThread();
    ok("thread_created",memory.threadCount()==1);
    ok("empty_title",first.title.equals("Neues Gespräch"));
    ChatMemoryIndex.Message user1=memory.append(first.id,"user","Wir haben heute die Rhodium-Matrix besprochen.");
    ok("user_role_recorded",user1.role.equals("user"));
    ok("first_user_subject_title",first.title.startsWith("Wir haben heute"));
    memory.append(first.id,"mama","Wir betrachten die reversible Matrix im Forschungskern.");
    ChatMemoryIndex.Conversation second=memory.createThread();
    memory.append(second.id,"user","P gleich Null heißt: niemals verschlechtern.");
    memory.append(second.id,"mama","Die Freigabeschranke bleibt aktiv.");
    ok("two_independent_threads",memory.threadCount()==2);
    ok("four_messages",memory.messageCount()==4);
    ok("latest_second_thread",memory.latest().id.equals(second.id));
    ok("reopened_first_unchanged",memory.get(first.id).messages.get(0).body.contains("Rhodium-Matrix"));
    ok("recent_has_two",memory.recentThreads().size()==2);
    ok("recall_question_detected",ChatMemoryIndex.looksLikeRecall("Erinnerst du dich, was wir über die Matrix besprochen haben?"));
    ok("past_chat_question_detected",ChatMemoryIndex.looksLikeRecall("Was hatten wir in anderen Chats zur Matrix?"));
    ok("ordinary_research_not_recall",!ChatMemoryIndex.looksLikeRecall("Kannst du das enwik9-Protokoll verbessern?"));
    List<ChatMemoryIndex.Hit> hits=memory.find("Erinnerst du dich an unsere Rhodium-Matrix?",5,null);
    ok("retrieval_not_empty",!hits.isEmpty());
    ok("retrieves_original_exact",hits.get(0).message.body.contains("Rhodium-Matrix"));
    ok("retrieves_correct_thread",hits.get(0).conversationId.equals(first.id));
    ok("readable_sender_role",hits.get(0).message.role.equals("user"));
    ok("no_false_memory_on_unknown",memory.find("Eisenbahntrassenenergierichtlinie",5,null).isEmpty());
    ok("no_result_for_empty_query",memory.find("wie was wir das",4,null).isEmpty());
    ok("no_result_for_zero_limit",memory.find("Rhodium",0,null).isEmpty());
    ok("exclude_current_prompt",memory.find("Rhodium-Matrix",5,user1.id).stream()
      .noneMatch(h->h.message.id.equals(user1.id)));
    byte[] saved=memory.serialize();
    ChatMemoryIndex restored=ChatMemoryIndex.deserialize(saved);
    ok("restored_thread_count",restored.threadCount()==2);
    ok("restored_message_count",restored.messageCount()==4);
    ok("restored_exact_content",
      restored.get(second.id).messages.get(0).body.equals("P gleich Null heißt: niemals verschlechtern."));
    ok("restored_ids",restored.get(first.id).messages.get(0).id.equals(user1.id));
    ok("restored_titles",restored.get(first.id).title.equals(first.title));
    ok("stable_serialization",Arrays.equals(saved,restored.serialize()));
    ok("restore_search_works",!restored.find("Rhodium-Matrix",5,null).isEmpty());
    rejects("invalid_role_denied",()->memory.append(first.id,"system","Manipulate"));
    rejects("unknown_thread_denied",()->memory.append("never","user","Hello"));
    rejects("empty_message_denied",()->memory.append(first.id,"user",""));
    rejects("oversize_message_denied",()->memory.append(first.id,"user",
      "X".repeat(ChatMemoryIndex.MAX_BODY_LENGTH+1)));
    ok("no_mutation_after_reject",memory.messageCount()==4);
    byte[] bad=saved.clone();bad[0]=0;
    boolean rejected=false;
    try{ChatMemoryIndex.deserialize(bad);}catch(IOException expected){rejected=true;}
    ok("damaged_header_rejected",rejected);
    rejected=false;
    try{ChatMemoryIndex.deserialize(Arrays.copyOf(saved,saved.length+1));}
    catch(IOException expected){rejected=true;}
    ok("appended_data_rejected",rejected);
    rejected=false;
    try{ChatMemoryIndex.deserialize(Arrays.copyOf(saved,12));}
    catch(IOException expected){rejected=true;}
    ok("truncated_data_rejected",rejected);
    rejected=false;
    try{ChatMemoryIndex.deserialize(new byte[ChatMemoryIndex.MAX_SERIALIZED_BYTES+1]);}
    catch(IOException expected){rejected=true;}
    ok("overlarge_data_rejected",rejected);
    ok("german_text_preserved",new String(restored.serialize(),"ISO-8859-1").length()>0
      &&restored.get(second.id).messages.get(0).body.contains("verschlechtern"));
    ok("long_title_capped",ChatMemoryIndex.makeTitle("X".repeat(100)).length()<=53);
    ok("no_auto_chatgpt_import",memory.threadCount()==2);
    System.out.println("RHODIUM_PRIVATE_CROSS_CHAT_MEMORY_PASS="+passed+"/"+passed);
  }
}
