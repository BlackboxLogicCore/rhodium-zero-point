"""Controlled research fixture only; never opens an installed app's directory."""
import hashlib,json,pathlib,subprocess,sys,time
jar=pathlib.Path(sys.argv[1]).resolve()
expected=sys.argv[2]
if hashlib.sha256(jar.read_bytes()).hexdigest()!=expected:
    raise SystemExit('JAR_PIN_MISMATCH')
logs=[]
def run(command):
    t=time.perf_counter()
    p=subprocess.run(command,capture_output=True,text=True,encoding='utf-8',timeout=90)
    logs.append(dict(command=command,ms=round((time.perf_counter()-t)*1000),exit=p.returncode,stdout=p.stdout,stderr=p.stderr))
    if p.returncode: raise RuntimeError(logs[-1])
    return p.stdout
for name in ['CommandRouter','ChatMemoryIndex','LocalKnowledgeIndex','P0MicroLab','PortableStateArchive','AtomicUserStateRepository']:
    output=run(['java','-cp',str(jar),'de.rhodiumgermany.mamamobile.'+name+'SelfTest'])
fixture=output.rsplit(' root=',1)[1].strip()
run(['node',str(jar.parent/'verify-atomic-state-fixture.js'),fixture])
receipt=dict(scope='CONTROLLED_PUBLIC_FIXTURES_REAL_FILESYSTEM_NOT_ANDROID',jar_sha256=expected,logs=logs,
             android_installed=False,power_loss_tested=False,main_activity_integrated=False)
with (jar.parent/'WINDOWS-VERIFICATION.json').open('x',encoding='utf-8') as f:
    json.dump(receipt,f,indent=2);f.write('\n')
print(json.dumps(receipt,indent=2))
