"""Bounded research ONNX view: raw initializer bytes stay in pinned original file.

No runtime import, inference, model download or original mutation. A view must be
placed next to the original and is usable only while that exact original exists.
Only top-level raw initializers are externalized; nested tensors are preserved.
"""
import hashlib, mmap, os, pathlib, re

MAX_VIEW_BYTES=8*1024*1024
MIN_EXTERNAL_BYTES=1024

def varint(buf,pos,end):
    value=0
    for shift in range(0,70,7):
        if pos>=end:raise ValueError('TRUNCATED_VARINT')
        byte=buf[pos];pos+=1
        if shift==63 and byte>1:raise ValueError('VARINT_OVERFLOW')
        value|=(byte&127)<<shift
        if byte<128:return value,pos
    raise ValueError('VARINT_OVERFLOW')

def fields(buf,start,end):
    pos=start
    while pos<end:
        key,pos=varint(buf,pos,end);number,wire=key>>3,key&7
        if not 1<=number<(1<<29):raise ValueError('FIELD_NUMBER')
        if wire==0:_,following=varint(buf,pos,end)
        elif wire in (1,5):following=pos+(8 if wire==1 else 4)
        elif wire==2:length,pos=varint(buf,pos,end);following=pos+length
        else:raise ValueError('WIRE_TYPE')
        if following>end:raise ValueError('TRUNCATED_FIELD')
        yield number,wire,pos,following
        pos=following

def vint(value):
    if not isinstance(value,int) or not 0<=value<(1<<64):raise ValueError('UINT64')
    result=bytearray()
    while value>127:result.append((value&127)|128);value>>=7
    result.append(value);return bytes(result)

def msg(number,payload):return vint((number<<3)|2)+vint(len(payload))+payload

def digest_file(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        while b:=f.read(1048576):h.update(b)
    return h.hexdigest()

def segments(buf,start,end):
    previous=start
    for n,w,a,b in fields(buf,start,end):
        yield n,w,previous,a,b
        previous=b

def initializer(buf,start,end,location):
    rows=list(segments(buf,start,end))
    if sum(b-p for n,_,p,_,b in rows if n!=9)>MAX_VIEW_BYTES:raise ValueError('TENSOR_METADATA_TOO_LARGE')
    if any(n==13 for n,_,_,_,_ in rows):raise ValueError('ALREADY_EXTERNAL')
    locations=[(w,a,b) for n,w,_,a,b in rows if n==14]
    if len(locations)>1 or any(w!=0 or varint(buf,a,b)[0]!=0 for w,a,b in locations):
        raise ValueError('EXTERNAL_OR_INVALID_LOCATION')
    raw=[(a,b) for n,w,_,a,b in rows if n==9 and w==2]
    if not raw:return bytes(buf[start:end]),None
    if len(raw)!=1:raise ValueError('MULTIPLE_RAW_PAYLOADS')
    if any(n in (4,5,6,7,10,11) for n,_,_,_,_ in rows):raise ValueError('MIXED_TENSOR_PAYLOADS')
    names=[bytes(buf[a:b]).decode('utf-8') for n,w,_,a,b in rows if n==8 and w==2]
    types=[varint(buf,a,b)[0] for n,w,_,a,b in rows if n==2 and w==0]
    if len(names)!=1 or not names[0] or len(types)!=1:raise ValueError('TENSOR_METADATA')
    dims=[]
    for n,w,_,a,b in rows:
        if n!=1:continue
        if w==0:dims.append(varint(buf,a,b)[0])
        elif w==2:
            while a<b:value,a=varint(buf,a,b);dims.append(value)
        else:raise ValueError('DIM_WIRE_TYPE')
    elements=1
    for d in dims:
        if d>=(1<<63):raise ValueError('NEGATIVE_DIMENSION')
        elements*=d
    sizes={1:4,2:1,3:1,4:2,5:2,6:4,7:8,9:1,10:2,11:8,12:4,13:8,16:2}
    if types[0] not in sizes:raise ValueError('UNSUPPORTED_RAW_TYPE')
    a,b=raw[0]
    if b-a!=elements*sizes[types[0]]:raise ValueError('TENSOR_LENGTH')
    if b-a<MIN_EXTERNAL_BYTES:return bytes(buf[start:end]),None
    result=b''.join(bytes(buf[p:q]) for n,_,p,_,q in rows if n not in (9,14))
    for key,value in (('location',location),('offset',str(a)),('length',str(b-a))):
        result+=msg(13,msg(1,key.encode())+msg(2,value.encode()))
    result+=b'\x70\x01' # TensorProto.data_location=EXTERNAL
    return result,{'name':names[0],'offset':a,'bytes':b-a,'sha256':hashlib.sha256(memoryview(buf)[a:b]).hexdigest()}

def create_view(source,destination,expected_sha256):
    source=pathlib.Path(source);destination=pathlib.Path(destination)
    if not re.fullmatch('[0-9a-f]{64}',expected_sha256 or ''):raise ValueError('EXPECTED_SHA256_REQUIRED')
    if source.is_symlink() or destination.is_symlink():raise ValueError('SYMLINK_REJECTED')
    if source.resolve()==destination.resolve():raise ValueError('ORIGINAL_CANNOT_BE_TARGET')
    if source.parent.resolve()!=destination.parent.resolve():raise ValueError('SAME_DIRECTORY_REQUIRED')
    if not re.fullmatch('[A-Za-z0-9_.-]+',source.name):raise ValueError('SIMPLE_BASENAME_REQUIRED')
    if destination.exists():raise FileExistsError(destination.name)
    if digest_file(source)!=expected_sha256:raise ValueError('SOURCE_HASH')
    tensors=[];chunks=[];view_size=0
    with source.open('rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as buf:
        top=list(segments(buf,0,len(buf)))
        if sum(n==7 and w==2 for n,w,_,_,_ in top)!=1:raise ValueError('ONE_GRAPH_REQUIRED')
        for n,w,p,a,b in top:
            if n!=7 or w!=2:
                if b-p>MAX_VIEW_BYTES:raise ValueError('NON_GRAPH_TOO_LARGE')
                view_size+=b-p
                if view_size>MAX_VIEW_BYTES:raise ValueError('VIEW_TOO_LARGE')
                chunks.append(bytes(buf[p:b]));continue
            graph=[];total=0;names=set()
            for k,t,q,x,y in segments(buf,a,b):
                if k==5 and t==2:
                    tensor,entry=initializer(buf,x,y,source.name);chunk=msg(5,tensor)
                    if entry:
                        if entry['name'] in names:raise ValueError('DUPLICATE_RAW_TENSOR_NAME')
                        names.add(entry['name']);tensors.append(entry)
                else:
                    if y-q>MAX_VIEW_BYTES:raise ValueError('NESTED_PAYLOAD_TOO_LARGE')
                    chunk=bytes(buf[q:y])
                total+=len(chunk)
                if total>MAX_VIEW_BYTES:raise ValueError('VIEW_TOO_LARGE')
                graph.append(chunk)
            graph_chunk=msg(7,b''.join(graph));view_size+=len(graph_chunk)
            if view_size>MAX_VIEW_BYTES:raise ValueError('VIEW_TOO_LARGE')
            chunks.append(graph_chunk)
    if not tensors:raise ValueError('NO_RAW_INITIALIZERS')
    view=b''.join(chunks)
    if len(view)>MAX_VIEW_BYTES:raise ValueError('VIEW_TOO_LARGE')
    if digest_file(source)!=expected_sha256:raise ValueError('SOURCE_CHANGED')
    with destination.open('xb') as f:
        f.write(view);f.flush();os.fsync(f.fileno())
    if destination.read_bytes()!=view:raise ValueError('VIEW_READBACK')
    if digest_file(source)!=expected_sha256:raise ValueError('SOURCE_CHANGED_AFTER_WRITE')
    return {'schema':'RHODIUM_EXTERNAL_WEIGHT_VIEW_V1','status':'BUILT_NOT_INFERENCE_VERIFIED',
            'source_path':str(source),'view_path':str(destination),'source_sha256':expected_sha256,
            'source_bytes':source.stat().st_size,'view_sha256':hashlib.sha256(view).hexdigest(),
            'view_bytes':len(view),'tensors':tensors,'original_mutated':False,
            'requires_original_file':True,'standalone_model':False,'inference_tested':False}
