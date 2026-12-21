import { readFileSync } from "node:fs";
import { test } from "node:test";
function check(page, lang) {
  const need=(ok,msg)=>{if(!ok)throw Error(lang+": "+msg)};
  const at=q=>{const i=page.indexOf(q);need(i>=0,"missing "+q);return i};
  const positions=['id="mission-title"','class="landing-rebus-headline"','id="values"','id="backed"'].map(at);
  need(positions.every((x,i)=>!i||x>positions[i-1]),"mission, product, culture, recognition in reading order");
  need(page.match(/<h1\b[^>]*>[\s\S]*?<\/h1>/g)?.length===1,"one top heading");
  need(page.includes(lang==="ja" ? 'id="mission-title">苦しみを終わらせる。' : 'id="mission-title">End suffering.'),"founder’s mission is the top heading");
  need(positions[1]<at('?ct=home_'+lang)&&at('?ct=home_'+lang)<positions[2],"iPhone CTA remains with the hero");
  const values=page.slice(positions[2],positions[3]);
  need(/One Flesh/.test(values)&&/Learn Deeply\. Build Further\./.test(values),"public values are visible with correct names");
  need((page.match(/id="values"/g)||[]).length===1,"no duplicate values anchor");
  need(page.includes("global_bootcamp_kyushu2.html")&&page.includes("https://futureagi.com/startups/"),"recognition links are exact primary sources");
  need(at('href="#surfaces"')<positions[0] && page.includes('id="let-go"'),"existing intervention and game remain");
}
for (const lang of ["en", "ja"]) test(lang+" leads with mission and keeps product, culture and primary recognition",()=>check(readFileSync(new URL("../pages/"+lang+".html",import.meta.url),"utf8"),lang));
