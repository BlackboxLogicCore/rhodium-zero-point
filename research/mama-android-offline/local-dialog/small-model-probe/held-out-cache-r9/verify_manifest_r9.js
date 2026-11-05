"use strict";
const fs=require("fs"),path=require("path"),crypto=require("crypto");
const R=__dirname,O=path.join(R,"probe-r9"),sha=b=>crypto.createHash("sha256").update(b).digest("hex");
const canonical=x=>x===null||typeof x!=="object"?JSON.stringify(x):Array.isArray(x)?"["+x.map(canonical).join(",")+"]":"{"+Object.keys(x).sort().map(k=>JSON.stringify(k)+":"+canonical(x[k])).join(",")+"}";
const m=JSON.parse(fs.readFileSync(path.join(O,"MANIFEST.json"),"utf8"));
let count=0;
for(const g of m.groups){
 const body={...g};delete body.group_sha256;
 if(sha(canonical(body))!==g.group_sha256)throw Error("GROUP");
 for(const e of g.objects){const b=fs.readFileSync(path.join(R,e.path));if(b.length!==e.bytes||sha(b)!==e.sha256)throw Error("OBJECT");count++;}
}
for(const e of m.external_objects){const b=fs.readFileSync(path.join(R,e.path));if(b.length!==e.bytes||sha(b)!==e.sha256)throw Error("EXTERNAL");count++;}
const body={...m};delete body.root_sha256;if(sha(canonical(body))!==m.root_sha256)throw Error("ROOT");
const r=JSON.parse(fs.readFileSync(path.join(O,"PACKAGE-RECEIPT.json"),"utf8")),b=fs.readFileSync(r.path);
if(b.length!==r.bytes||sha(b)!==r.sha256)throw Error("ARCHIVE");
const git=crypto.createHash("sha1").update(Buffer.from("blob "+b.length+"\0")).update(b).digest("hex");
if(git!==r.git_blob_sha1)throw Error("GIT");
const result={schema:"RHODIUM_R9_INDEPENDENT_MANIFEST_CHECK",status:"PASS_CURRENT_HASH_CHAIN_ONLY",objects_read:count,canonical_groups:2,root_sha256:m.root_sha256,archive_sha256:sha(b),archive_git_blob_sha1:git,zip_members_reparsed:false,neural_inference_recomputed:false,source_sha256:sha(fs.readFileSync(__filename))};
fs.writeFileSync(path.join(O,"INDEPENDENT-MANIFEST-VERIFICATION.json"),JSON.stringify(result,null,2)+"\n",{flag:"wx"});
console.log(JSON.stringify(result));
