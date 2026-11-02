'use strict';
// Public temporary fixture directories only; compares every retained original byte.
const fs=require('fs'),path=require('path'),crypto=require('crypto');
const root=process.argv[2];if(!root)throw Error('fixture root required');
const dir=path.join(root,'shared-user-state-v1','legacy-preserved-v1');
const m=JSON.parse(fs.readFileSync(path.join(dir,'LEGACY-MANIFEST.json'),'utf8'));
if(m.format!=='RHODIUM_LEGACY_CAPTURE_V1'||m.objects.length!==6)throw Error('manifest');
const names=['chat-base.bin','chat-bak.bin','chat-new.bin','knowledge-base.bin','knowledge-bak.bin','knowledge-new.bin'];
const originals=['private-chat/rhodium-chat-ledger.bin','private-chat/rhodium-chat-ledger.bin.bak','private-chat/rhodium-chat-ledger.bin.new','private-knowledge/rhodium-sources.bin','private-knowledge/rhodium-sources.bin.bak','private-knowledge/rhodium-sources.bin.new'];
let checked=0;
for(let i=0;i<6;i++){
 const e=m.objects[i];if(e.name!==names[i])throw Error('object identity');
 const p=path.join(root,originals[i]);
 if(!e.present){if(fs.existsSync(p))throw Error('unexpected original');continue;}
 const a=fs.readFileSync(p),b=fs.readFileSync(path.join(dir,names[i]));
 if(!a.equals(b)||a.length!==e.bytes||crypto.createHash('sha256').update(a).digest('hex')!==e.sha256)throw Error('original/backup mismatch');checked++;
}
console.log(JSON.stringify({result:'PASS_LEGACY_ORIGINAL_BACKUP_BYTES_AND_SHA256',objects_checked:checked,scope:'CONTROLLED_PUBLIC_FIXTURE_ONLY'}));
