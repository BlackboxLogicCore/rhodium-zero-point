"""Fresh deterministic PUBLIC fixture files; no device/owner data access."""
import hashlib,json,pathlib,subprocess,time,uuid
from external_weight_view import create_view
from test_external_weight_view import model
ROOT=pathlib.Path(__file__).resolve().parent
def main():
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--output',type=pathlib.Path,required=True);args=p.parse_args()
    out=args.output.resolve();out.mkdir(parents=True,exist_ok=False);start=time.perf_counter();rows=[]
    for name,payload in [('small',b'PUBLIC-WEIGHT-FIXTURE'*4096),('five-mib',bytes(range(256))*20480)]:
        folder=out/name;folder.mkdir();source=folder/'fixture.onnx';view=folder/'fixture-view.onnx'
        original=model(payload);source.write_bytes(original);pin=hashlib.sha256(original).hexdigest()
        r=create_view(source,view,pin);receipt=folder/'VIEW-RECEIPT.json';receipt.write_text(json.dumps(r,indent=2)+'\n')
        process=subprocess.run(['node',str(ROOT/'verify_external_view.js'),str(source),str(view),str(receipt)],capture_output=True,text=True,timeout=30)
        if process.returncode:raise RuntimeError(process.stderr)
        oracle=json.loads(process.stdout)
        if source.read_bytes()!=original:raise RuntimeError('ORIGINAL_BYTES_CHANGED')
        rows.append({'case':name,'source_bytes':len(original),'view_bytes':view.stat().st_size,'weight_bytes':len(payload),
                     'source_sha256':pin,'view_sha256':r['view_sha256'],'original_readback_byte_equal':True,'oracle':oracle,
                     'source_path':str(source),'view_path':str(view)})
    result={'schema':'RHODIUM_EXTERNAL_WEIGHT_VIEW_FIXTURE_R6','status':'PASS_CONTROLLED_FIXTURE_BYTE_OFFSETS_ONLY',
            'cases':rows,'elapsed_seconds':time.perf_counter()-start,'owner_data_used':False,'real_model_tested':False,
            'inference_tested':False,'windows_tested':False,'device_acceptance':False,'signature':'UNSIGNED',
            'source_hashes':{x.name:hashlib.sha256(x.read_bytes()).hexdigest() for x in ROOT.iterdir() if x.suffix in ('.py','.js')}}
    (out/'VERIFICATION.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
if __name__=='__main__':main()
