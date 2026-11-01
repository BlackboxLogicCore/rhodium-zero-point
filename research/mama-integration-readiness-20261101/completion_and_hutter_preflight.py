#!/usr/bin/env python3
"""Rhodium project completion/Hutter feasibility gate, evidence-only.

No enwik9 benchmark, no network downloads, no production writes. It refuses
to infer Hutter success from small synthetic packet tests or a 9-bit trigger.
All outputs are limited to CI's disposable research report directory.
"""
import hashlib
import json
import pathlib

HERE=pathlib.Path(__file__).resolve().parent
REPO=HERE.parents[1]
BASE=REPO/"research/mama-p0-levers-20261101"
OUT=HERE/"reports"
OFFICIAL_RECORD=100_424_672
OFFICIAL_MINIMUM_PRIZE_SIZE_UPPER_EXCLUSIVE=99_420_425
ENWIK9_BYTES=1_000_000_000
REPORTED_HISTORICAL_LZMA_1GB_BYTES=230_153_052

def hash_bytes(data):
    return hashlib.sha256(data).hexdigest().upper()

def main():
    register=json.loads((BASE/"HEBEL-REGISTER-V1.json").read_text(encoding="utf-8"))
    proof=json.loads((BASE/"RHODIUM-MAMA-P0-FORSCHUNGSABNAHME-20261101.json").read_text(encoding="utf-8"))
    checks={}
    def test(label,ok):
        assert ok,"PRECONDITION_FAIL:"+label
        checks[label]="PASS"
    test("60_lever_slots_registered",len(register["positions"])==60)
    test("52_plus_five_plus_three_distinct",register["claimed_sets"]["base"]==52 and
          register["claimed_sets"]["additional_group_five"]==5 and
          register["claimed_sets"]["additional_group_three"]==3)
    test("60_lever_original_definitions_unknown",all(
          x["canonical_source_status"]=="UNRESOLVED" for x in register["positions"]))
    test("do_not_claim_live_60_integration",
          not any(x["integration_status"]=="VERIFIED" for x in register["positions"]))
    test("18_historical_steps_not_verified",proof["lever_register"]["historical_18_step_definitions_verified"] is False)
    test("micro_test_13_cases",proof["artifacts"]["pure_microresearch"]["cases"]==13)
    test("micro_test_8_fixed_algorithms",proof["artifacts"]["pure_microresearch"]["algorithms"]==8)
    test("micro_test_7_saved_and_6_fallback",
          proof["artifacts"]["pure_microresearch"]["improved_cases"]==7 and
          proof["artifacts"]["pure_microresearch"]["unchanged_fallback_cases"]==6)
    test("micro_synthetic_not_hutter","Synthetic" in
          " ".join(proof["limitations"]))
    test("micro_program_decoder_not_counted",any(
          "Python standard-library decoder" in x for x in proof["limitations"]))
    test("no_live_owner_submission",proof["owner_tresor_live_submission"] is False)
    test("no_live_phone_update",proof["mobile_installed_updated"] is False)
    test("no_model_or_open_reasoning",any(
          "No true own conversational AI" in x for x in proof["limitations"]))
    test("no_live_selfrepair",proof["artifacts"]["selfbootstrap"]["status"]=="PASS" and
          proof["policy"]["existing_originals"]=="NEVER_MODIFY_WITHOUT_SEPARATE_OWNER_GATE")
    test("external_genuine_hutter_unmeasured",any(
          "not enwik9" in x for x in proof["limitations"]))
    test("official_threshold_is_99_million_not_99",OFFICIAL_MINIMUM_PRIZE_SIZE_UPPER_EXCLUSIVE>99_000_000)

    max_eligible=OFFICIAL_MINIMUM_PRIZE_SIZE_UPPER_EXCLUSIVE-1
    margin_vs_current_record=OFFICIAL_RECORD-max_eligible
    margin_vs_hist_baseline=REPORTED_HISTORICAL_LZMA_1GB_BYTES-max_eligible
    test("minimum_prize_size_whole_bytes",max_eligible==99_420_424)
    test("record_delta_exact",margin_vs_current_record==1_004_248)
    test("historical_baseline_delta_exact",margin_vs_hist_baseline==130_732_628)

    # Explicitly separate proven sandbox behavior from missing live capabilities.
    gates=[
      ("exact_native_mama_source_sha256","PASS_RESEARCH_SNAPSHOT", "SHA256 pinned exact original"),
      ("small_synthetic_compression_two_passes","PASS_RESEARCH_ONLY", "13 cases, 8 fixed codecs; 7 gain, 6 RAW"),
      ("isolated_research_executor_double_pass","PASS_RESEARCH_ONLY", "1 verified micro result per CI run"),
      ("isolated_verified_template_bootstrap","PASS_RESEARCH_ONLY", "17/17 sandbox checks; pre-provided trusted templates"),
      ("error8_11_13_7_samsung_voice_live","BLOCKED", "Device reports errors; successful speech not verified"),
      ("actual_local_language_reasoning_model","BLOCKED", "No genuine free-dialogue inference engine"),
      ("owner_gateway_authenticated_submit_tool","BLOCKED", "Connected OwnerDirect MCP supports status and evidence reads only"),
      ("owner_gateway_signed_research_reply_tool","BLOCKED", "No live dispatch-reply receipt"),
      ("actual_52_plus_5_plus_3_original_lever_definitions","BLOCKED", "60 reported slots; canonical mapping unverified"),
      ("canonical_18_step_sequence","BLOCKED", "Only prototype sequence independently defined"),
      ("live_self_improving_mama_loop","BLOCKED", "Sandbox algorithm selection is bounded and not deployed"),
      ("live_owner_agent_verified_research_promotion","BLOCKED", "Needs owner approval and P0 double verification"),
      ("real_enwik9_1gb_cold_restore","BLOCKED", "No fresh full corpus/test evidence from this research"),
      ("hutter_self_contained_program_plus_archive_score","BLOCKED", "Decoder, executable and model bytes not fully scored"),
      ("under_official_1pct_prize_threshold","BLOCKED", "No comparable Hutter full test"),
      ("hutter_resource_compliance","BLOCKED", "No CPU/RAM/time 1GB compliance proof"),
    ]
    passes=[g for g in gates if g[1].startswith("PASS")]
    blocked=[g for g in gates if g[1]=="BLOCKED"]
    result={
      "schema":"RHODIUM_MAMA_COMPLETION_AND_HUTTER_FEASIBILITY_AUDIT_V1",
      "classification":"PRIVATE_RESEARCH_ONLY_NO_EXECUTION",
      "frozen_source":"research/mama-p0-levers-microresearch-20261101",
      "official_hutter_numbers_verified_from_official_website_20261101":{
        "source_bytes":ENWIK9_BYTES,
        "last_record_total_bytes":OFFICIAL_RECORD,
        "strict_minimum_prize_threshold_exclusive":OFFICIAL_MINIMUM_PRIZE_SIZE_UPPER_EXCLUSIVE,
        "largest_eligible_integer_total_bytes":max_eligible,
        "extra_saving_vs_record_required":margin_vs_current_record,
      },
      "historical_local_reference_not_refetched":{
        "recorded_lzma_1gb_bytes":REPORTED_HISTORICAL_LZMA_1GB_BYTES,
        "further_saving_needed_to_qualify":margin_vs_hist_baseline,
        "percent_reduction_needed":round(100*margin_vs_hist_baseline/REPORTED_HISTORICAL_LZMA_1GB_BYTES,3),
        "evidence_level":"REGISTERED_HISTORICALLY_NOT_RECHECKED_SOURCE_FILES",
      },
      "capability_gates":[{"name":a,"state":b,"evidence_or_blocker":c} for a,b,c in gates],
      "gate_passed_research_only":len(passes),
      "gate_blocked":len(blocked),
      "all_ready":False,
      "hutter_will_win":"NOT_DEMONSTRATED_NOT_PREDICTABLE_FROM_SYNTHETIC_TESTS",
      "p0_scope":"reject unproved/degrading releases; does NOT imply guaranteed optimal compression",
      "previous_1_1_byte_trigger":"Receiver preknowledge/blueprint must be fully included in self-contained restore accounting.",
      "official_rules":["https://prize.hutter1.net/","https://prize.hutter1.net/hrules.htm"],
      "verification_checks":checks,
      "verification_checks_passed":len(checks),
      "verification_checks_total":len(checks),
      "real_hutter_test_executed":False,
      "live_mama_modified":False,
      "workerbox_modified":False,
      "priority_next_actions":[
        "Owner agent signed authenticated command/receipt gateway, without third-party agent or Desktop Commander production control",
        "One installed mobile Mama app: reliable offline ASR with confirmed device behavior; local dialogue model or truthful capability limitations",
        "Recover canonical 52+5+3 and historical 18-step descriptions, map source evidence and integration coverage",
        "P0 double-pass on each independent candidate and full accounted decoder/blueprint/recipient information",
        "Measure official enwik9 self-contained total size and resources only upon explicit later request",
      ],
    }
    OUT.mkdir(parents=True,exist_ok=True)
    p=OUT/"RHODIUM-MAMA-COMPLETION-AND-HUTTER-GATE.json"
    p.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
    sha=hash_bytes(p.read_bytes())
    (OUT/"RHODIUM-MAMA-COMPLETION-AND-HUTTER-GATE.sha256").write_text(
      sha+"  "+p.name+"\n",encoding="ascii")
    print("RHODIUM_COMPLETION_GATES_RESEARCH_PASS=%d"%len(passes))
    print("RHODIUM_COMPLETION_GATES_BLOCKED=%d"%len(blocked))
    print("RHODIUM_HUTTER_PRIZE_READY=NO")
    print("OFFICIAL_HUTTER_MAX_ELIGIBLE_BYTES=%d"%max_eligible)
    print("HISTORICAL_LZMA_EXTRA_SAVINGS_BYTES=%d"%margin_vs_hist_baseline)
    print("VERIFICATION_CHECKS=%d/%d"%(len(checks),len(checks)))
    print("FULL_ENWIK9_TEST_RUN=NO")
    print("REPORT_SHA256="+sha)

if __name__=="__main__":
    main()
