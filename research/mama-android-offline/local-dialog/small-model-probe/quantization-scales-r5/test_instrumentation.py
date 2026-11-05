import ast, importlib.util, pathlib, tempfile, unittest
P=pathlib.Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('instrument',P/'probe_scales_r5.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
wire=P/'probe_cache_r4.py'
if not wire.is_file():wire=P.parent/'cache-diagnostic-r4/probe_cache_r4.py'
raw=wire.read_bytes()
ns={};nodes=[n for n in ast.parse(raw).body if isinstance(n,ast.FunctionDef) and n.name in ('fields','varint')]
exec(compile(ast.Module(body=nodes,type_ignores=[]),'wire_reader','exec'),ns);fields=ns['fields'];varint=ns['varint']
def graph(count):
    f=m.message_field
    nodes=[]
    for i in range(count):
        node=f(4,b'DynamicQuantizeLinear')+b''.join(f(2,s.encode()) for s in (f'q{i}',f's{i}',f'z{i}'))
        nodes.append(f(1,node))
    return b''.join(nodes)+f(5,b'preserved_initializer_bytes')
def model(g):return b'\x08\x08'+m.message_field(2,b'producer')+m.message_field(7,g)+m.message_field(14,b'metadata')
class InstrumentationTests(unittest.TestCase):
    def test_uint64_boundaries(self):
        for value in (0,127,128,16384,(1<<64)-1):
            b=m.encode_varint(value);self.assertEqual(varint(b,0,len(b)),(value,len(b)))
    def test_negative_rejected(self):
        with self.assertRaises(ValueError):m.encode_varint(-1)
    def test_uint64_overflow_rejected(self):
        with self.assertRaises(ValueError):m.encode_varint(1<<64)
    def test_scalar_float_output(self):
        b=m.scalar_float_output('scale');entry=list(fields(b,0,len(b)));self.assertEqual(entry[0][:2],(12,2))
        vi=list(fields(b,entry[0][2],entry[0][3]));self.assertEqual(b[vi[0][2]:vi[0][3]],b'scale')
        self.assertIn(b'\x08\x01\x12\x00',b)
    def test_original_graph_and_other_fields_preserved(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d);g=graph(120);src=model(g);(p/'a').write_bytes(src)
            self.assertEqual(len(m.append_scale_outputs(p/'a',p/'b',fields)),120)
            derived=(p/'b').read_bytes();before=list(fields(src,0,len(src)));after=list(fields(derived,0,len(derived)))
            self.assertEqual([(n,w) for n,w,_,_ in before],[(n,w) for n,w,_,_ in after])
            for (n,w,a,b),(_,_,x,y) in zip(before,after):
                if n==7:
                    self.assertEqual(derived[x:x+len(g)],g);self.assertEqual(len(list(fields(derived,x+len(g),y))),120)
                else:self.assertEqual(src[a:b],derived[x:y])
            self.assertEqual((p/'a').read_bytes(),src)
    def test_wrong_graph_count_creates_no_derivative(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d);(p/'a').write_bytes(model(graph(1)))
            with self.assertRaises(ValueError):m.append_scale_outputs(p/'a',p/'b',fields)
            self.assertFalse((p/'b').exists())
    def test_existing_destination_preserved(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d);(p/'a').write_bytes(model(graph(120)));(p/'b').write_bytes(b'keep')
            with self.assertRaises(FileExistsError):m.append_scale_outputs(p/'a',p/'b',fields)
            self.assertEqual((p/'b').read_bytes(),b'keep')
if __name__=='__main__':unittest.main()
