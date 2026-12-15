import {WebR} from "webr";
import fs from "node:fs";
import crypto from "node:crypto";
const r=new WebR();
try {
 await r.init();
 const source=fs.readFileSync("../beast/funcs for feature engineering.R","utf8");
 console.log("R_VERSION",await r.evalRString("R.version.string"));
 await r.evalRVoid(source.replace(/\r\n/g,"\n"));
 await r.evalRVoid("set.seed(1208)");
 const out=[];
 for(let i=0;i<=10;i++){
  const p=i/10, H=i===0?0:7, prob=i===0?1:p;
  const val=await r.evalRNumber(`as.numeric(CPC15_BEASTpred(3,1,3,'-',1,${H},${prob},0,'-',1,0,0,nBlocks=1,nTrials=1,firstFeedbackBlock=2))`);
  if(!Number.isFinite(val)||val<0||val>1)throw Error("probability");
  out.push({p,beast:val});console.log("BEAST",p,val);
 }
 fs.writeFileSync("../beast_predictions.json",JSON.stringify({source_sha256:crypto.createHash("sha256").update(source).digest("hex"),R:await r.evalRString("R.version.string"),webr:"0.6.1",seed:1208,simulations_per_condition:6000,predictions:out},null,2)+"\n");
}finally{r.close()}
