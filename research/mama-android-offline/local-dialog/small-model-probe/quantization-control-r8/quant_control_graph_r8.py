"""Research-only controlled rewrite of pinned small ONNX weight view."""
import hashlib,importlib.util,pathlib,struct,math
ROOT=pathlib.Path(__file__).resolve().parent
p=ROOT/"external_weight_view_r7.py"
if hashlib.sha256(p.read_bytes()).hexdigest()!="520b4239a7d7b1e3dd503a43449308653c73e79c3c027d335a3e8fcee850e6d7":raise RuntimeError("READER_PIN")
s=importlib.util.spec_from_file_location("wire_r7",p);wire=importlib.util.module_from_spec(s);s.loader.exec_module(wire)
msg,vint,segments=wire.msg,wire.vint,wire.segments
def locate(data):
    top=list(segments(data,0,len(data)));graphs=[r for r in top if r[0]==7 and r[1]==2]
    if len(graphs)!=1:raise ValueError("GRAPH_COUNT")
    return top,graphs[0]
def description(data,a,b):
    rows=list(segments(data,a,b))
    strings=lambda n:[data[x:y].decode() for k,w,_,x,y in rows if k==n and w==2]
    if strings(4)!=["DynamicQuantizeLinear"] or strings(7) not in ([],[""]):return None
    inputs,outputs=strings(1),strings(2)
    if len(inputs)!=1 or len(outputs)!=3 or any(k==5 for k,_,_,_,_ in rows):raise ValueError("DQL_SIGNATURE")
    return {"input":inputs[0],"outputs":outputs,"name":(strings(3) or ["anonymous"])[0]}
def describe(data):
    _,g=locate(data);nodes=[]
    for n,w,_,a,b in segments(data,g[3],g[4]):
        if n==1 and w==2:
            d=description(data,a,b)
            if d:nodes.append(d)
    if len(nodes)!=120 or len({q for n in nodes for q in n["outputs"]})!=360:raise ValueError("EXPECTED_120_DQL")
    return nodes
def scalar_output(name,dtype):
    tensor=vint(8)+vint(dtype)+msg(2,b"")
    return msg(12,msg(1,name.encode())+msg(2,msg(1,tensor)))
def rebuild(data,graph):
    top,g=locate(data)
    result=b"".join(msg(7,graph) if n==7 else data[p:b] for n,w,p,a,b in top)
    if len(result)>8*1024*1024:raise ValueError("VIEW_BOUND")
    return result
def instrument(data):
    nodes=describe(data);_,g=locate(data)
    addition=b"".join(scalar_output(n["outputs"][1],1)+scalar_output(n["outputs"][2],2) for n in nodes)
    return rebuild(data,data[g[3]:g[4]]+addition),nodes
def constant(output,dtype,raw,name):
    tensor=vint(16)+vint(dtype)+msg(9,raw)
    attr=msg(1,b"value")+msg(5,tensor)+vint(20<<3)+vint(4)
    return msg(2,output.encode())+msg(3,name.encode())+msg(4,b"Constant")+msg(5,attr)
def freeze(data,calibration):
    nodes=describe(data)
    if set(calibration)!={n["outputs"][1] for n in nodes}:raise ValueError("CALIBRATION_NAMES")
    top,g=locate(data);chunks=[]
    for k,w,p,a,b in segments(data,g[3],g[4]):
        d=description(data,a,b) if k==1 and w==2 else None
        if not d:chunks.append(data[p:b]);continue
        q=calibration[d["outputs"][1]]
        scale=bytes.fromhex(q["scale_f32le"]);zero=bytes.fromhex(q["zero_u8"])
        if len(scale)!=4 or len(zero)!=1 or not math.isfinite(struct.unpack("<f",scale)[0]) or struct.unpack("<f",scale)[0]<=0:raise ValueError("CALIBRATION_VALUE")
        y,ys,yz=d["outputs"];stem=d["name"]+"/rhodium_r8"
        chunks.append(msg(1,constant(ys,1,scale,stem+"/scale")))
        chunks.append(msg(1,constant(yz,2,zero,stem+"/zero")))
        quant=b"".join(msg(1,x.encode()) for x in (d["input"],ys,yz))+msg(2,y.encode())+msg(3,(stem+"/quantize").encode())+msg(4,b"QuantizeLinear")
        chunks.append(msg(1,quant))
    return rebuild(data,b"".join(chunks))
