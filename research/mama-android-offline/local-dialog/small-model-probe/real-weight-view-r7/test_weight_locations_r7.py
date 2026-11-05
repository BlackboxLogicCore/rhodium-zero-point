import importlib.util,pathlib,unittest,io,sys,json,hashlib
ROOT=pathlib.Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location("v",ROOT/"external_weight_view_r7.py");m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
def raw_tensor(location=b"\x70\x00",size=1024):
    return m.msg(8,b"fixture_weight")+b"\x10\x02\x08"+m.vint(size)+m.msg(9,b"a"*size)+location
class LocationTests(unittest.TestCase):
    def test_explicit_default_is_accepted(self):
        data=raw_tensor();result,entry=m.initializer(data,0,len(data),"model.onnx")
        self.assertEqual(entry["bytes"],1024)
        values=[m.varint(result,a,b)[0] for n,w,a,b in m.fields(result,0,len(result)) if n==14 and w==0]
        self.assertEqual(values,[1])
    def test_small_initializer_is_retained_inline(self):
        data=raw_tensor(size=1023);result,entry=m.initializer(data,0,len(data),"model.onnx")
        self.assertIsNone(entry);self.assertEqual(result,data)
    def test_external_is_rejected(self):
        data=raw_tensor(b"\x70\x01")
        with self.assertRaises(ValueError):m.initializer(data,0,len(data),"model.onnx")
    def test_duplicate_default_is_rejected(self):
        data=raw_tensor(b"\x70\x00\x70\x00")
        with self.assertRaises(ValueError):m.initializer(data,0,len(data),"model.onnx")
    def test_malformed_location_is_rejected(self):
        data=raw_tensor(m.msg(14,b"bad"))
        with self.assertRaises(ValueError):m.initializer(data,0,len(data),"model.onnx")
if __name__=="__main__":
    label=sys.argv.pop(1);stream=io.StringIO()
    result=unittest.TextTestRunner(stream=stream,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(LocationTests))
    text=stream.getvalue()
    with (ROOT/"probe-r7"/("LOCATION-"+label+".log")).open("x",encoding="utf-8") as f:f.write(text)
    print(text,flush=True)
    print(json.dumps({"label":label,"tests":result.testsRun,"errors":len(result.errors),"failures":len(result.failures),"helper_sha256":hashlib.sha256((ROOT/"external_weight_view_r7.py").read_bytes()).hexdigest()}))
    raise SystemExit(0 if result.wasSuccessful() else 1)
