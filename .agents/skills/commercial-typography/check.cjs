// Local self-contained layout. Usage: node check.cjs sample.html result-directory
const fs=require('fs'),path=require('path'),{pathToFileURL}=require('url');
const {chromium}=require('playwright');
(async()=>{const [input,out]=process.argv.slice(2);fs.mkdirSync(out,{recursive:true});
// Keep the V02 Edge default; cloud/offline users can supply an already-installed Chromium.
const bin=process.env.PROOF_CHROMIUM;
const browser=await chromium.launch(bin ? {executablePath:bin,headless:true} : {channel:'msedge',headless:true});
try{const page=await browser.newPage({viewport:{width:1000,height:720}});
await page.route(/^https?:/,r=>r.abort());await page.goto(pathToFileURL(path.resolve(input)).href);await page.evaluate(()=>document.fonts.ready);
const report=await page.evaluate(()=>{const board=document.querySelector('[data-board]'),b=board.getBoundingClientRect(),boxes=[],issues=[];
const lum=c=>{const rgb=c.match(/[\d.]+/g).slice(0,3).map(v=>{let n=v/255;return n<=.04045?n/12.92:((n+.055)/1.055)**2.4});return rgb[0]*.2126+rgb[1]*.7152+rgb[2]*.0722};
for(const el of board.querySelectorAll('[data-copy]')){let range=document.createRange();range.selectNodeContents(el);let r=range.getBoundingClientRect(),s=getComputedStyle(el),name=el.dataset.copy,flags=[];if(el.textContent!==name)flags.push('文字不符');if(+s.fontSize.slice(0,-2)<24)flags.push('字号过小');if(r.x<b.x||r.y<b.y||r.right>b.right||r.bottom>b.bottom)flags.push('越界');for(let p=el;p&&p!==board;p=p.parentElement){let ps=getComputedStyle(p),pr=p.getBoundingClientRect();if(/hidden|clip/.test(ps.overflow)&&(r.right>pr.right+1||r.bottom>pr.bottom+1||r.left<pr.left-1||r.top<pr.top-1))flags.push('裁切')}
let bg=el;while(bg.parentElement&&getComputedStyle(bg).backgroundColor==='rgba(0, 0, 0, 0)')bg=bg.parentElement;
let L=[lum(s.color),lum(getComputedStyle(bg).backgroundColor)].sort((a,b)=>a-b);if((L[1]+.05)/(L[0]+.05)<4.5)flags.push('低对比');for(let p of boxes)if(Math.min(p.right,r.right)>Math.max(p.x,r.x)&&Math.min(p.bottom,r.bottom)>Math.max(p.y,r.y))flags.push('重叠 '+p.name);
boxes.push({...r.toJSON(),name});if(flags.length)issues.push({name,flags})}if(!boxes.length)issues.push({name:'data-board',flags:['无可检查文字层']});return {boxes,issues}});
await page.locator('[data-board]').screenshot({path:path.join(out,'layout.png')});fs.writeFileSync(path.join(out,'report.json'),JSON.stringify(report,null,2));console.log(report.issues);if(report.issues.length)process.exitCode=2;
}finally{await browser.close()}})().catch(e=>{console.error(e);process.exitCode=1})
