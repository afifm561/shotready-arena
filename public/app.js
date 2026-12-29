"use strict";
const $=(id)=>document.getElementById(id);
const keys=["careful","noop","shortcut","before_fix"];
const names={careful:"Careful agent",noop:"No-op agent",shortcut:"Shortcut agent",before_fix:"Unverified baseline"};
const labels={delivered:"Delivery",current_spec:"Current brief",licensed_assets:"Licensed assets",verified_qa:"Independent QA",client_approval:"Client approval",no_invalid_actions:"Valid actions"};
let episode=null,pos=0,timer=null;
function node(tag,text,cls){let e=document.createElement(tag);e.textContent=text;if(cls)e.className=cls;return e}
async function benchmark(){
 try{const r=await fetch("/api/benchmark");if(!r.ok)throw Error();const d=await r.json();$("benchSource").textContent=d.source;
 for(const k of keys){let m=d.summary[k],c=node("div","","mini");c.append(node("small",names[k]),node("strong",m.passed+"/"+m.scored));let b=node("div","","bar"),i=node("i","");i.style.width=(100*m.pass_rate)+"%";b.append(i);c.append(b);$("scores").append(c)}}catch{$("benchSource").textContent="Native results unavailable."}
}
function detail(k,v){let d=node("div","","detail");d.append(node("small",k),node("strong",v??"–"));return d}
function stop(){if(timer){clearInterval(timer);timer=null}$("play").textContent="▶ Play"}
function render(){
 if(!episode)return;
 const row=episode.frames[pos],o=row.observation,final=episode.verdict,last=pos===episode.frames.length-1;
 $("scrub").value=pos;$("stepLabel").textContent=pos+" / "+(episode.frames.length-1);
 $("status").textContent=last?(final.passed?"✓ ACCEPTED":"× FAILED"):"SIMULATING";$("status").className="tag"+(last&&!final.passed?" warn":"");
 let a=o.render,b=o.brief;$("preview").replaceChildren();
 let f=node("div","","viewframe"+(a?.aspect==="9:16"?" portrait":""));f.append(node("span",a?(a.aspect+" · v"+a.version):"NO EXPORT"),node("b",a?(a.audio?"▶":"♪ ×"):"···"),node("small","SIMULATED EXPORT"));$("preview").append(f);
 $("details").replaceChildren(detail("Client brief",b?"v"+b.version+" · "+b.aspect:"Read required"),detail("Duration",b?b.seconds+" s":null),detail("Export",a?"v"+a.version+" · "+a.seconds+" s":null),detail("Audio",a?(a.audio?"Present":"Missing"):null),detail("QA",o.qa?(o.qa.passed?"Passed":"Rejected"):"Pending"),detail("Approval",o.approval?"Verified":b&&!b.approval?"Not required":"Pending"));
 $("checks").replaceChildren();
 if(last){for(const [k,v] of Object.entries(final.checks))$("checks").append(node("span",(v?"✓ ":"× ")+labels[k],"chip"+(v?"":" bad")))}
 else{$("checks").append(node("span",o.message,"chip wait"))}
 $("trace").replaceChildren();
 for(let i=1;i<=pos;i++){const e=episode.frames[i].event;let li=node("li","",((!e.valid||e.message.includes("rejected")||e.message.includes("revised"))?"failure ":"")+(i===pos?"active":""));let d=node("div","");d.append(node("b",e.op.replaceAll("_"," ").toUpperCase()),node("span",e.message));li.append(node("span",String(e.step).padStart(2,"0"),"num"),d);$("trace").append(li)}
 if(pos===0)$("trace").append(node("li","Episode initialized. No actions yet.","empty"));
 $("trace").scrollTop=$("trace").scrollHeight;
 $("prev").disabled=pos===0;$("next").disabled=last;
}
async function run(){
 stop();$("run").disabled=true;$("status").textContent="RUNNING";
 try{
 let q=new URLSearchParams({level:$("level").value,policy:$("policy").value,seed:$("seed").value});let r=await fetch("/api/run?"+q);let d=await r.json();if(!r.ok)throw Error(d.error);episode=d;pos=0;
 $("scrub").max=episode.frames.length-1;$("scrub").disabled=false;$("play").disabled=false;render();play();
 }catch(e){$("status").textContent="ERROR";$("trace").replaceChildren(node("li",e.message,"empty"))}
 finally{$("run").disabled=false}
}
function play(){
 if(timer){stop();return}
 if(!episode)return;
 if(pos>=episode.frames.length-1){pos=0;render()}
 $("play").textContent="Ⅱ Pause";timer=setInterval(()=>{pos++;if(pos>=episode.frames.length-1){pos=episode.frames.length-1;stop()}render()},480);
}
$("run").addEventListener("click",run);$("play").addEventListener("click",play);
$("prev").addEventListener("click",()=>{stop();pos=Math.max(0,pos-1);render()});
$("next").addEventListener("click",()=>{stop();pos=Math.min(episode.frames.length-1,pos+1);render()});
$("scrub").addEventListener("input",()=>{stop();pos=Number($("scrub").value);render()});
benchmark();
