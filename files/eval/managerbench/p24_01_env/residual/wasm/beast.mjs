import {WebR} from "webr";
import fs from "node:fs";
import crypto from "node:crypto";
const src=fs.readFileSync("/tmp/anicca-theory.Aegcaq/beast/funcs for feature engineering.R","utf8");
const r=new WebR();await r.init();
try{
 await r.evalRVoid(src.replace(/\r\n/g,"\n"));
 await r.evalRVoid("set.seed(1209)");
 // Same author simulation; reduced Monte Carlo budget in wrapper, not full BEASTpred.
 await r.evalRVoid('pilot <- function(h,l,p,H,L,P){a<-CPC18_getDist(h,p,l,"-",1);b<-CPC18_getDist(H,P,L,"-",1);a<-a[a[,2]>0,,drop=FALSE];b<-b[b[,2]>0,,drop=FALSE];mean(replicate(1000,CPC15_BEASTsimulation(a,b,0,0,1,1,2)[1]))}');
 const out={};
 for(const s of ["dev_train","dev_validation","external"]){
  const rows=fs.readFileSync("../"+s+"_inputs.jsonl","utf8").trim().split("\n").map(JSON.parse);
  out[s]=[];
  for(const x of rows){
   let [h,l,p,H,L,P]=x.lotteries;
   if(h===l){p=1}
   if(H===L){P=1}
   const v=await r.evalRNumber(`pilot(${h},${l},${p},${H},${L},${P})`);
   if(!Number.isFinite(v)||v<0||v>1)throw Error("probability");
   out[s].push({id:x.id,p:v});
  }
  console.log(s,rows.length);
 }
 fs.writeFileSync("../beast.json",JSON.stringify({source_sha256:crypto.createHash("sha256").update(src).digest("hex"),R:await r.evalRString("R.version.string"),seed:1209,draws:1000,results:out})+"\n");
}finally{r.close()}
