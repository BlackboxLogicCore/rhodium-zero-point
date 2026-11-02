'use strict';
// PUBLIC CONTROLLED FIXTURE ONLY. No owner keys or private app directories.
const fs=require('fs'),path=require('path'),crypto=require('crypto');
const dir=process.argv[2];if(!dir)throw Error('fixture directory required');
const data=fs.readFileSync(path.join(dir,'active-state.bin'));
const hash=b=>crypto.createHash('sha256').update(b).digest();
if(data.length<48||data.toString('ascii',0,8)!=='RHPAIR01')throw Error('format');
const body=data.subarray(0,-32);if(!hash(body).equals(data.subarray(-32)))throw Error('checksum');
let p=8;const nc=body.readInt32BE(p);p+=4;if(nc<0||nc>10*1024*1024||p+nc+4>body.length)throw Error('chat size');
const c=body.subarray(p,p+nc);p+=nc;const nk=body.readInt32BE(p);p+=4;
if(nk<0||nk>9*1024*1024||p+nk!==body.length)throw Error('knowledge size');
const k=body.subarray(p);
if(!c.equals(fs.readFileSync(path.join(dir,'expected-chat.bin')))||!k.equals(fs.readFileSync(path.join(dir,'expected-knowledge.bin'))))throw Error('byte mismatch');
console.log(JSON.stringify({scope:'CONTROLLED_FIXTURE_ONLY',result:'PASS_PAIR_CHECKSUM_AND_BYTES',chat_sha256:hash(c).toString('hex'),knowledge_sha256:hash(k).toString('hex'),pair_sha256:hash(data).toString('hex')}));
