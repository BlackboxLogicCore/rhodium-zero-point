"""Framing checks extract only parser functions; no runtime/model import."""
import ast, collections, mmap, pathlib, unittest
source=pathlib.Path(__file__).with_name('probe_cache_r4.py').read_text()
nodes=[n for n in ast.parse(source).body if isinstance(n,ast.FunctionDef) and n.name in ('varint','fields','graph_ops')]
scope={'collections':collections,'mmap':mmap}
exec(compile(ast.Module(body=nodes,type_ignores=[]),'wire_functions','exec'),scope)

class WireTests(unittest.TestCase):
    def parse(self,b):return list(scope['fields'](b,0,len(b)))
    def test_varint_and_length(self):self.assertEqual(self.parse(b'\x08\x01\x12\x02OK'),[(1,0,1,2),(2,2,4,6)])
    def test_fixed32(self):self.assertEqual(self.parse(b'\x0d\0\0\0\0'),[(1,5,1,5)])
    def test_truncated_varint(self):
        with self.assertRaises(ValueError):self.parse(b'\x80')
    def test_zero_field(self):
        with self.assertRaises(ValueError):self.parse(b'\0')
    def test_truncated_length(self):
        with self.assertRaises(ValueError):self.parse(b'\x12\x04x')
    def test_group_wire(self):
        with self.assertRaises(ValueError):self.parse(b'\x0b')
    def test_truncated_fixed(self):
        with self.assertRaises(ValueError):self.parse(b'\x09x')
    def test_overflow(self):
        with self.assertRaises(ValueError):self.parse(b'\x08'+b'\xff'*10)

if __name__=='__main__':unittest.main()
