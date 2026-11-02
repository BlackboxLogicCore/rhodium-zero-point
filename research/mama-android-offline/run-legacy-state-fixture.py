"""Controlled public fixture suite; never opens installed Android app data."""
import hashlib,json,pathlib,subprocess,sys,time
jar=pathlib.Path(sys.argv[1]).resolve();expected=sys.argv[2]
if hashlib.sha256(jar.read_bytes()).hexdigest()!=expected:raise SystemExit('JAR_PIN_MISMATCH')
logs=[]
def run(command):
 t=time.perf_counter();p=subprocess.run(command,capture_output=True,text=True,encoding='utf-8',timeout=90)
 logs.append(dict(command=command,ms=round((time.perf_counter()-t)*1000),exit=p.returncode,stdout=p.stdout,stderr=p.stderr))
 if p.returncode:raise RuntimeError(logs[-1])
 return p.stdout
for name in ['CommandRouter','ChatMemoryIndex','LocalKnowledgeIndex','P0MicroLab','PortableStateArchive','AtomicUserStateRepository','LegacyStateMigration']:
 output=run(['java','-cp',str(jar),'de.rhodiumgermany.mamamobile.'+name+'SelfTest'])
 if name=='LegacyStateMigration':
  fixture=output.rsplit(' root=',1)[1].strip()
  run(['node',str(jar.parent/'verify-legacy-state-fixture.js'),fixture])
receipt=dict(scope='CONTROLLED_LEGACY_FILES_NOT_ANDROID_BUILD_OR_DEVICE',jar_sha256=expected,logs=logs,android_build=False,real_owner_migration=False)
with (jar.parent/'WINDOWS-VERIFICATION.json').open('x',encoding='utf-8') as f:json.dump(receipt,f,indent=2);f.write('\n')
print(json.dumps(receipt,indent=2))
