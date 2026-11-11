from pathlib import Path
from hashlib import sha256
import sys, subprocess
root=Path(sys.argv[1])
worker=(root/'probe_system_prompt_r13.py').read_bytes()
guard=(root/'run_guarded_system_prompt_r13.py').read_bytes()
old=b'77a89445039e7a6a6ff39f123fb125584352b1ca82bb6524a05e1d14df71d767'
assert sha256(worker).hexdigest().encode()==old
assert sha256(guard).hexdigest()=='9596cd85b472597be89bab2da6bc3edcf49a2ccc3ac3a165072f38427c0133d1'
assert worker.count(b'len(ids) > 128')==1
worker=worker.replace(b'probe-r13',b'probe-r13-context192').replace(b'len(ids) > 128',b'len(ids) > 192')
guard=guard.replace(b'probe-r13',b'probe-r13-context192').replace(b'probe_system_prompt_r13.py',b'probe_system_prompt_r13_context192.py').replace(old,sha256(worker).hexdigest().encode())
for name,data in [('probe_system_prompt_r13_context192.py',worker),('run_guarded_system_prompt_r13_context192.py',guard)]:
    with (root/name).open('xb') as f:
        f.write(data)
    print(name,sha256(data).hexdigest(),flush=True)
raise SystemExit(subprocess.call([sys.executable,'-B',str(root/'run_guarded_system_prompt_r13_context192.py')]))
