import importlib.util,pathlib,mmap,json,collections,hashlib
ROOT=pathlib.Path(__file__).resolve().parent
p=ROOT/"external_weight_view_r6.py"
assert hashlib.sha256(p.read_bytes()).hexdigest()=="de56abba5ce71644ff955a8c47e363f06fa3fc6d137621f16c103346b0d45b7f"
s=importlib.util.spec_from_file_location("v",p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
counts=collections.Counter();tensors=0
with (ROOT/"model/model_int8.onnx").open("rb") as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as b:
    g=[(x,y) for n,w,_,x,y in m.segments(b,0,len(b)) if n==7 and w==2][0]
    for n,w,_,x,y in m.segments(b,*g):
        if n!=5 or w!=2:continue
        tensors+=1;rows=list(m.fields(b,x,y))
        loc=[(w2,m.varint(b,a,c)[0] if w2==0 else "BAD_WIRE") for n2,w2,a,c in rows if n2==14]
        counts[json.dumps(loc)]+=1
        counts["EXTERNAL_DATA_ENTRIES"]+=sum(n2==13 for n2,_,_,_ in rows)
print(json.dumps({"initializers":tensors,"locations":dict(counts)}))
