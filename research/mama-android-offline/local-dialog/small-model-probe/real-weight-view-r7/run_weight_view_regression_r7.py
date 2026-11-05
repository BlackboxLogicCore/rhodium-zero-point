import pathlib,sys,unittest,importlib.util,io,json,hashlib
ROOT=pathlib.Path(__file__).resolve().parent
p=ROOT/"test_weight_view_regression_r7.py";s=importlib.util.spec_from_file_location("regression",p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
stream=io.StringIO();r=unittest.TextTestRunner(stream=stream,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromModule(m))
report={"schema":"RHODIUM_WEIGHT_VIEW_REGRESSION_R7","tests":r.testsRun,"errors":len(r.errors),"failures":len(r.failures),"skipped":r.skipped,"success":r.wasSuccessful(),"log":stream.getvalue(),"helper_sha256":hashlib.sha256((ROOT/"external_weight_view_r7.py").read_bytes()).hexdigest(),"test_sha256":hashlib.sha256(p.read_bytes()).hexdigest()}
with (ROOT/"probe-r7-r3/REGRESSION-VERIFICATION.json").open("x",encoding="utf-8") as f:json.dump(report,f,indent=2)
print(json.dumps(report));raise SystemExit(0 if r.wasSuccessful() else 1)
