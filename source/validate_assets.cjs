const fs=require('fs');const path=require('path');const v=require('gltf-validator');
const root=process.argv[2];
(async()=>{let manifest=JSON.parse(fs.readFileSync(root+'/manifest.json'));let reports=[];
for(const item of manifest){let b=fs.readFileSync(path.join(root,item.file));let gltf=JSON.parse(b.subarray(20,20+b.readUInt32LE(12)).toString());let res=await v.validateBytes(new Uint8Array(b),{uri:item.file,maxIssues:100});
let tris=gltf.meshes.flatMap(m=>m.primitives).reduce((a,p)=>a+(p.indices!=null?gltf.accessors[p.indices].count:gltf.accessors[p.attributes.POSITION].count)/3,0);
let summary={...item,bytes:b.length,triangles:tris,materials:gltf.materials.length,textures:gltf.images?.length||0,drawCalls:gltf.meshes.flatMap(m=>m.primitives).length,clips:(gltf.animations||[]).map(a=>a.name),skins:gltf.skins?.length||0,errors:res.issues.numErrors,warnings:res.issues.numWarnings,issues:res.issues.messages};reports.push(summary);console.log(item.file,summary.triangles,summary.clips,summary.errors,summary.warnings,summary.issues.filter(i=>i.severity<=1).map(i=>i.code));}
fs.writeFileSync(root+'/manifest.json',JSON.stringify(reports.map(({issues,...r})=>r),null,2));fs.writeFileSync(root+'/validation.json',JSON.stringify(reports,null,2));if(reports.some(r=>r.errors))process.exitCode=1;})();
