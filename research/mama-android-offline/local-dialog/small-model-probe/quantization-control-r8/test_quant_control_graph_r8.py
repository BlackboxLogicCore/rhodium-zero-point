import pathlib,sys,unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
import quant_control_graph_r8 as q
def model(count=120):
    nodes=[]
    for i in range(count):
        node=q.msg(1,b"x")+b"".join(q.msg(2,t.encode()) for t in ("y"+str(i),"s"+str(i),"z"+str(i)))+q.msg(3,("d"+str(i)).encode())+q.msg(4,b"DynamicQuantizeLinear")
        nodes.append(q.msg(1,node))
    return b"\x08\x08"+q.msg(7,b"".join(nodes)+q.msg(10,b"preserved"))
class Tests(unittest.TestCase):
    def setUp(self):self.data=model();self.cal={"s"+str(i):{"scale_f32le":"0000803f","zero_u8":"80"} for i in range(120)}
    def test_instrument_preserves_graph_prefix(self):
        out,n=q.instrument(self.data);_,a=q.locate(self.data);_,b=q.locate(out)
        self.assertEqual(out[b[3]:b[3]+a[4]-a[3]],self.data[a[3]:a[4]]);self.assertEqual(len(n),120)
    def test_freeze_replaces_120_nodes_by_360(self):
        out=q.freeze(self.data,self.cal);_,g=q.locate(out);ops=[]
        for n,w,_,a,b in q.segments(out,g[3],g[4]):
            if n==1:ops.extend(out[x:y].decode() for k,t,_,x,y in q.segments(out,a,b) if k==4 and t==2)
        self.assertEqual(ops.count("Constant"),240);self.assertEqual(ops.count("QuantizeLinear"),120);self.assertNotIn("DynamicQuantizeLinear",ops);self.assertIn(b"preserved",out)
    def test_missing_calibration_rejected(self):
        del self.cal["s0"]
        with self.assertRaises(ValueError):q.freeze(self.data,self.cal)
    def test_zero_scale_rejected(self):
        self.cal["s0"]["scale_f32le"]="00000000"
        with self.assertRaises(ValueError):q.freeze(self.data,self.cal)
    def test_wrong_node_count_rejected(self):
        with self.assertRaises(ValueError):q.instrument(model(119))
    def test_nan_scale_rejected(self):
        self.cal["s0"]["scale_f32le"]="0000c07f"
        with self.assertRaises(ValueError):q.freeze(self.data,self.cal)
if __name__=="__main__":unittest.main()
