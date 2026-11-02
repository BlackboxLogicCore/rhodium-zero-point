"""Controlled public fixture driver, outside the Box core. Never uses owner data."""
import hashlib
import json
from pathlib import Path
import subprocess
import time

base = Path(__file__).resolve().parent
jar = base/'rhodium-portable-state-fixture-v1.jar'
expected_jar = '0ba13a6f63e968b8476bd822026fe9fd5ca9d007af50d85015d95fde1b7567ba'
assert hashlib.sha256(jar.read_bytes()).hexdigest() == expected_jar, 'FIXTURE_JAR_MISMATCH'
fixture = base/'fixture'
assert hashlib.sha256((fixture/'state.rhsa').read_bytes()).hexdigest() == '86ca7d135dac16824cd1de87fe48c7971f626a0eb18a699dc1267921c13e330d'
java = ['java', '-cp', str(jar), 'de.rhodiumgermany.mamamobile.PortableStateArchiveSelfTest']
results = []


def run(command, kind):
    start = time.perf_counter_ns()
    result = subprocess.run(command, capture_output=True, text=True, check=True)
    results.append(dict(kind=kind, elapsed_ms=(time.perf_counter_ns()-start)//1000000,
                        exit_code=result.returncode, output=result.stdout.strip()))


run(java, 'JAVA_BEHAVIOR_FIXTURES')
run(['node', str(base/'verify-portable-state-fixture.js'), str(fixture)], 'INDEPENDENT_NODE_FIXTURE')
for number in (1, 2):
    destination = base/('restore-'+str(number))
    run(java+['restore', str(fixture), str(destination)], 'FRESH_JAVA_RESTORE_'+str(number))
    for name in ('chat.bin', 'knowledge.bin'):
        expected = (fixture/name).read_bytes()
        actual = (destination/name).read_bytes()
        assert actual == expected, 'RESTORED_BYTES_DIFFER'
        assert hashlib.sha256(actual).digest() == hashlib.sha256(expected).digest()
proof = dict(schema='RHODIUM_PORTABLE_STATE_CONTROLLED_FIXTURE_V1',
             status='PASS_DATA_ARCHIVE_CONTROLLED_FIXTURE', results=results,
             jar_sha256=expected_jar,
             archive_sha256=hashlib.sha256((fixture/'state.rhsa').read_bytes()).hexdigest(),
             restored_sha256={name:hashlib.sha256((fixture/name).read_bytes()).hexdigest()
                              for name in ('chat.bin', 'knowledge.bin')},
             byte_identical_restores=2, data_scope='PUBLIC_CONTROLLED_CHAT_AND_KNOWLEDGE_FIXTURES',
             apk_build=False, android_device_acceptance=False, real_owner_data_used=False,
             current_app_storage_changed=False, full_mama_restore=False, dialogue_ai=False)
with (base/'WINDOWS-VERIFICATION.json').open('x', encoding='utf-8') as stream:
    json.dump(proof, stream, indent=2)
print(json.dumps(proof))
