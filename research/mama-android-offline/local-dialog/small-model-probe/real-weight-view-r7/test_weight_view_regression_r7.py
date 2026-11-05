import hashlib, pathlib, tempfile, unittest
import sys
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
from external_weight_view_r7 import create_view, fields, msg, vint

def model(raw=b'PUBLIC-WEIGHT-FIXTURE'*4096, external=False):
    tensor=msg(8,b'weight')+b'\x10\x02'+b'\x08'+vint(len(raw))+msg(9,raw)
    if external:tensor+=msg(13,msg(1,b'location')+msg(2,b'other.bin'))
    node=msg(1,b'weight')+msg(2,b'result')+msg(4,b'Identity')
    shape=msg(1,b'\x08'+vint(len(raw)))
    vi=msg(1,b'result')+msg(2,msg(1,b'\x08\x02'+msg(2,shape)))
    graph=msg(1,node)+msg(2,b'public_fixture')+msg(5,tensor)+msg(10,b'preserved_graph_note')+msg(12,vi)
    return b'\x08\x08'+msg(2,b'fixture')+msg(7,graph)+msg(8,b'\x10\x0d')+msg(14,msg(1,b'note')+msg(2,b'preserved_model_metadata'))

class ViewTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.p=pathlib.Path(self.tmp.name)
        self.src=self.p/'original.onnx';self.dst=self.p/'view.onnx';self.raw=model();self.src.write_bytes(self.raw)
        self.pin=hashlib.sha256(self.raw).hexdigest()
    def test_weights_reference_original_offsets(self):
        r=create_view(self.src,self.dst,self.pin)
        self.assertEqual(self.src.read_bytes(),self.raw);self.assertLess(self.dst.stat().st_size,1024)
        self.assertEqual(len(r['tensors']),1)
        t=r['tensors'][0];b=self.raw[t['offset']:t['offset']+t['bytes']]
        self.assertEqual(b,b'PUBLIC-WEIGHT-FIXTURE'*4096);self.assertEqual(hashlib.sha256(b).hexdigest(),t['sha256'])
    def test_bad_source_hash_writes_nothing(self):
        with self.assertRaises(ValueError):create_view(self.src,self.dst,'0'*64)
        self.assertFalse(self.dst.exists())
    def test_missing_pin_rejected(self):
        with self.assertRaises(ValueError):create_view(self.src,self.dst,'')
        self.assertFalse(self.dst.exists())
    def test_existing_destination_preserved(self):
        self.dst.write_bytes(b'KEEP')
        with self.assertRaises(FileExistsError):create_view(self.src,self.dst,self.pin)
        self.assertEqual(self.dst.read_bytes(),b'KEEP')
    def test_source_cannot_be_destination(self):
        with self.assertRaises(ValueError):create_view(self.src,self.src,self.pin)
        self.assertEqual(self.src.read_bytes(),self.raw)
    def test_other_directory_rejected(self):
        d=self.p/'other';d.mkdir()
        with self.assertRaises(ValueError):create_view(self.src,d/'view.onnx',self.pin)
        self.assertFalse((d/'view.onnx').exists())
    def test_symlink_source_rejected(self):
        link=self.p/'link.onnx'
        try:link.symlink_to(self.src)
        except OSError as e:
            if getattr(e,'winerror',None)==1314:self.skipTest('Windows symlink privilege unavailable')
            raise
        with self.assertRaises(ValueError):create_view(link,self.dst,self.pin)
    def test_existing_external_reference_rejected(self):
        self.src.write_bytes(model(external=True))
        with self.assertRaises(ValueError):create_view(self.src,self.dst,hashlib.sha256(self.src.read_bytes()).hexdigest())
        self.assertFalse(self.dst.exists())
    def test_truncated_model_rejected(self):
        b=self.raw[:-1];self.src.write_bytes(b)
        with self.assertRaises(ValueError):create_view(self.src,self.dst,hashlib.sha256(b).hexdigest())
        self.assertFalse(self.dst.exists())
    def test_no_initializer_rejected(self):
        b=msg(7,msg(1,msg(4,b'Identity')));self.src.write_bytes(b)
        with self.assertRaises(ValueError):create_view(self.src,self.dst,hashlib.sha256(b).hexdigest())
        self.assertFalse(self.dst.exists())
    def test_duplicate_graph_rejected(self):
        b=self.raw+msg(7,b'');self.src.write_bytes(b)
        with self.assertRaises(ValueError):create_view(self.src,self.dst,hashlib.sha256(b).hexdigest())
    def test_other_fields_preserved(self):
        create_view(self.src,self.dst,self.pin);b=self.dst.read_bytes()
        arows=list(fields(self.raw,0,len(self.raw)));brows=list(fields(b,0,len(b)))
        for (n,w,x,y),(_,_,u,v) in zip(arows,brows):
            if n!=7:self.assertEqual(self.raw[x:y],b[u:v])
        self.assertIn(b'preserved_graph_note',b)

if __name__=='__main__':unittest.main()
