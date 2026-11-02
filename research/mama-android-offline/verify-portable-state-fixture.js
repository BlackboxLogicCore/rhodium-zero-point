'use strict';
// Independent oracle for PUBLIC CONTROLLED FIXTURES ONLY. Not an owner-key tool.
const fs=require('fs'),crypto=require('crypto'),path=require('path');
const assert=(ok,name)=>{if(!ok)throw Error(name);};
try{
  assert(process.argv.length===3,'USAGE: node verify-portable-state-fixture.js FIXTURE_DIRECTORY');
  const base=process.argv[2],archive=fs.readFileSync(path.join(base,'state.rhsa'));
  assert(archive.length>=60&&archive.length<=20*1024*1024,'SIZE');
  assert(archive.subarray(0,8).toString('ascii')==='RHSTATE1','MAGIC');
  assert(archive.readUInt32BE(8)===600000,'KDF_PARAMETERS');
  const size=archive.readUInt32BE(40);assert(archive.length===44+size+16,'LENGTH');
  const key=crypto.pbkdf2Sync('FIXTURE-ONLY-not-an-owner-key',archive.subarray(12,28),600000,32,'sha256');
  let plain;
  try{
    const decipher=crypto.createDecipheriv('aes-256-gcm',key,archive.subarray(28,40));
    decipher.setAAD(archive.subarray(0,44));decipher.setAuthTag(archive.subarray(archive.length-16));
    plain=Buffer.concat([decipher.update(archive.subarray(44,archive.length-16)),decipher.final()]);
  }finally{key.fill(0);}
  const csize=plain.readUInt32BE(0);assert(csize<=10*1024*1024&&csize+8<=plain.length,'CHAT_SIZE');
  const ksize=plain.readUInt32BE(4+csize);assert(ksize<=9*1024*1024&&8+csize+ksize===plain.length,'KNOWLEDGE_SIZE');
  const chat=plain.subarray(4,4+csize),knowledge=plain.subarray(8+csize);
  assert(chat.equals(fs.readFileSync(path.join(base,'chat.bin'))),'CHAT_BYTE_MISMATCH');
  assert(knowledge.equals(fs.readFileSync(path.join(base,'knowledge.bin'))),'KNOWLEDGE_BYTE_MISMATCH');
  const sha=b=>crypto.createHash('sha256').update(b).digest('hex');
  process.stdout.write(JSON.stringify({status:'PASS_INDEPENDENT_CONTROLLED_FIXTURE',chat_sha256:sha(chat),knowledge_sha256:sha(knowledge),archive_sha256:sha(archive),android_acceptance:false})+'\n');
  plain.fill(0);
}catch(error){process.stderr.write('VERIFY_FAILED: '+error.message+'\n');process.exitCode=1;}
