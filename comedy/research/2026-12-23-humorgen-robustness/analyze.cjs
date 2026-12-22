"use strict";
// Obtain ARR.tex from upstream; verify Git blob SHA before parsing. No external training content is included.
function analyze(tex){
 const labels=["htb_llama_full","htb_qwen_full","semeval_llama_full","semeval_qwen_full"], names=["HTB/Llama","HTB/Qwen","SemEval/Llama","SemEval/Qwen"];
 const models={"Base Qwen-7B":"base","HumorGen SFT-7B":"sft","HumorGen DPO-7B":"dpo","HumorGen GRPO-7B":"grpo","HumorGen SFT-Think-7B":"sft_think","HumorGen DPO-Think-7B":"dpo_think","HumorGen GRPO-Think-7B":"grpo_think"};
 const pairs=[["sft","base"],["dpo","sft"],["grpo","sft"],["sft_think","sft"],["dpo_think","dpo"],["grpo_think","grpo"],["dpo_think","sft_think"],["grpo_think","sft_think"]];
 const r2=x=>Math.round(x*100)/100;const data={},rows=[];
 for(let j=0;j<labels.length;j++){const end=tex.indexOf("\\label{tab:"+labels[j]+"}");if(end<0)throw Error("missing table");const start=tex.lastIndexOf("\\begin{tabular}",end);const d={};for(let line of tex.slice(start,end).split("\n")){line=line.replace(/\\textbf\{([^{}]+)\}/g,"$1");const cols=line.split("&").map(x=>x.trim());if(cols.length<4||!models[cols[1]])continue;const m=cols[3].match(/\[([\d.]+),\s*([\d.]+)\]/);if(!m)throw Error("missing interval");d[models[cols[1]]]=[Number(cols[2]),Number(m[1]),Number(m[2])];}if(Object.keys(d).length!==7)throw Error("bad row count");data[names[j]]=d;for(const [a,b] of pairs){let x=d[a],y=d[b];rows.push({condition:names[j],contrast:a+"-"+b,delta:r2(x[0]-y[0]),endpoint_envelope:[r2(x[1]-y[2]),r2(x[2]-y[1])]});}}
 const summary={};for(const [a,b] of pairs){const k=a+"-"+b,rr=rows.filter(x=>x.contrast===k);summary[k]={positive:rr.filter(x=>x.delta>0).length,negative:rr.filter(x=>x.delta<0).length,strict_envelope_positive:rr.filter(x=>x.endpoint_envelope[0]>0).length,strict_envelope_negative:rr.filter(x=>x.endpoint_envelope[1]<0).length,min_delta:Math.min(...rr.map(x=>x.delta)),max_delta:Math.max(...rr.map(x=>x.delta))};}
 const regret_summary={};for(const m of Object.values(models).filter(m=>m!=="base")){let v=Object.values(data).map(d=>r2(Math.max(...Object.entries(d).filter(([k])=>k!=="base").map(([,x])=>x[0]))-d[m][0]));regret_summary[m]={mean:Math.round(v.reduce((a,b)=>a+b,0)/4*10000)/10000,max:Math.max(...v),by_cell:v};}
 let c=1,p=0;for(let i=0;i<=60;i++){if(i>=35)p+=c;if(i<60)c=c*(60-i)/(i+1);}return {data,contrasts:rows,summary,regret_summary,conditional_binary_iid_null_p:2*p/2**60};
}
const fs=require("node:fs"),crypto=require("node:crypto");
const b=fs.readFileSync(process.argv[2]);
const sha=crypto.createHash("sha1").update("blob "+b.length+"\0").update(b).digest("hex");
if(sha!=="a87e378395b1812e31d9f3ef796d201268881221")throw Error("source SHA mismatch");
console.log(JSON.stringify(analyze(b.toString("utf8")),null,2));
