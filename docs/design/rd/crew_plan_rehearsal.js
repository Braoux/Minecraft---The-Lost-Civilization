"use strict";
const result=(()=>{
// #220: fictional paper logic only; no Minecraft, vehicle, runtime or players.
const roles = ["pilot","navigator","engineer","operator"];
const widths = [1,2], actions = ["depart","chooseA","chooseB","inspect","fold","deploy","allocate","advance","return"];
const j = x => JSON.stringify(x);
const init = (actual) => ({phase:"dock",actual,knownA:null,route:null,shape:"deployed",reserve:4,protectedReturn:1,allocation:null,inspected:false,spent:0,optionalReadingAvailable:false});
const cost = r => r==="A"?1:r==="B"?3:Infinity;
const size = shape => shape==="deployed"?3:2;
function act(s,role,a){
  const n={...s}, refusal=()=>s;
  if(s.phase==="home")return refusal();
  if(roles.includes(role)&&a==="return"){
    if(s.phase==="dock"){n.phase="home";n.allocation=null;return n;}
    if(!s.protectedReturn)return refusal();
    n.phase="home";n.protectedReturn=0;n.spent++;n.allocation=null;return n;
  }
  if(role==="pilot"&&a==="depart"&&s.phase==="dock"){n.phase="junction";return n;}
  if(s.phase!=="dock"&&s.phase!=="junction")return refusal();
  if(role==="navigator"&&(a==="chooseA"||a==="chooseB")){
    const r=a.slice(-1); if(r===s.route)return refusal();
    n.route=r;n.allocation=null;return n;
  }
  if(role==="operator"&&(a==="fold"||a==="deploy")){
    const shape=a==="fold"?"folded":"deployed"; if(shape===s.shape)return refusal();
    n.shape=shape;n.allocation=null;return n;
  }
  if(role==="engineer"&&a==="inspect"&&s.phase==="junction"&&!s.inspected&&s.reserve>=1){
    n.knownA=s.actual;n.inspected=true;n.reserve--;n.spent++;n.allocation=null;return n;
  }
  if(role==="engineer"&&a==="allocate"&&s.route&&s.reserve>=cost(s.route)&&s.allocation!==s.route){n.allocation=s.route;return n;}
  if(role==="pilot"&&a==="advance"&&s.phase==="junction"&&s.route&&s.allocation===s.route){
    const limit=s.route==="A"?s.knownA:3;
    if(limit===null||size(s.shape)>limit||s.reserve<cost(s.route))return refusal();
    n.phase="destination";n.reserve-=cost(s.route);n.spent+=cost(s.route);n.optionalReadingAvailable=(s.shape==="deployed");n.allocation=null;return n;
  }
  return refusal();
}
function run(s,seq){for(const [r,a] of seq)s=act(s,r,a);return s;}
function creditRequestAllowed(mode,completion,crew,evidence){
  // Separate fictional policy predicate; no actual award ever issued by this model.
  if(mode!=="episode-fixture"||completion!==true||evidence!==true||!Array.isArray(crew))return false;
  const core=crew.filter(p=>p&&roles.includes(p.role));
  return core.length===4 && core.every(p=>typeof p.id==="string"&&p.id.length>0&&p.authentic===true&&p.onboard===true&&p.active===true) &&
    new Set(core.map(p=>p.role)).size===4 && new Set(core.map(p=>p.id)).size===4;
}
let tests=0;function ck(cond,msg){tests++;if(!cond)throw Error(msg);}
const prepare=(width,route,shape,inspect)=>run(init(width),[
  ["pilot","depart"],["navigator","choose"+route],
  ...(shape==="folded"?[["operator","fold"]]:[]),
  ...(inspect?[["engineer","inspect"]]:[]),["engineer","allocate"]]);
const table=[];
for(const w of widths)for(const route of ["A","B"])for(const shape of ["folded","deployed"])for(const inspected of [false,true]){
 const s=prepare(w,route,shape,inspected),t=act(s,"pilot","advance");
 const expected=route==="B"||(inspected&&w===2&&shape==="folded");
 ck((t.phase==="destination")===expected,"width/route/shape/inspection truth table");
 if(!expected)ck(j(s)===j(t),"refusal unchanged");
 if(expected)ck(t.optionalReadingAvailable===(shape==="deployed"),"optional instrument evidence");
 table.push({w,knownA:s.knownA,route,shape,expected,remaining:expected?t.reserve:null});
}
let a=act(prepare(2,"A","folded",true),"pilot","advance");
let b=act(prepare(2,"B","deployed",false),"pilot","advance");
ck(a.reserve>b.reserve&&!a.optionalReadingAvailable&&b.optionalReadingAvailable,"two nondominated options reserve vs optional reading");
a=act(a,"pilot","return");b=act(b,"pilot","return");
ck(a.phase===b.phase&&a.phase==="home"&&a.protectedReturn===0&&b.protectedReturn===0,"return from both options");
const inspectedB=run(prepare(1,"B","deployed",true),[["pilot","advance"],["pilot","return"]]);
ck(inspectedB.spent===5&&inspectedB.reserve===0&&inspectedB.protectedReturn===0&&inspectedB.phase==="home","inspection1+B3+return1 exact");
const blocked=prepare(1,"A","folded",true),replanned=run(blocked,[["pilot","advance"],["navigator","chooseB"],["operator","deploy"],["engineer","allocate"],["pilot","advance"],["pilot","return"]]);
ck(replanned.phase==="home"&&replanned.optionalReadingAvailable,"refusal can replan B and return");
const plan=[["pilot","depart"],["navigator","chooseA"],["operator","fold"],["engineer","inspect"],["engineer","allocate"],["pilot","advance"]];
ck(run(init(2),plan).phase==="destination","all four role effects present");
for(const role of roles){
 const without=run(init(2),plan.filter(x=>x[0]!==role));
 ck(without.phase!=="destination"&&act(without,roles.find(r=>r!==role),"return").phase==="home","ablation "+role+" alters intended outcome, preserves return");
}
const crew=Array.from({length:5},(_,i)=>({id:String(i),role:roles[i]??"support",authentic:true,onboard:true,active:true}));
for(let n=0;n<=5;n++){
 ck(!creditRequestAllowed("practice",true,crew.slice(0,n),true),"practice never requests credit "+n);
 ck(creditRequestAllowed("episode-fixture",true,crew.slice(0,n),true)===(n>=4),"four-distinct policy "+n);
}
ck(!creditRequestAllowed("episode-fixture",true,[crew[0],crew[0],crew[1],crew[2]],true),"duplicate seat");
ck(!creditRequestAllowed("episode-fixture",true,crew.slice(0,4).map((p,i)=>i===0?{...p,active:false}:p),true),"absence");
ck(!creditRequestAllowed("episode-fixture",true,crew.slice(0,4).map((p,i)=>i===0?{...p,id:""}:p),true),"missing identity");
ck(!creditRequestAllowed("episode-fixture",true,crew.slice(0,4),false),"missing external evidence");
ck(!creditRequestAllowed("episode-fixture",false,crew.slice(0,4),true),"no completion");
ck(!creditRequestAllowed("episode-fixture",true,crew.slice(0,4).map(p=>({...p,role:"pilot"})),true),"same role cannot meet the four-post condition");
ck(!creditRequestAllowed("episode-fixture",true,crew.slice(0,4).map((p,i)=>i===1?{...p,id:crew[0].id}:p),true),"one actor cannot occupy two roles");
ck(!creditRequestAllowed("episode-fixture",true,[...crew.slice(0,3),crew[4]],true),"support cannot substitute a missing post");
ck(!creditRequestAllowed("episode-fixture",true,[...crew.slice(0,4),{...crew[0],id:"extra"}],true),"conflicting fifth core assignment refused");
ck(!creditRequestAllowed("episode-fixture",true,crew.slice(0,4).map((p,i)=>i===0?{...p,onboard:false}:p),true),"not aboard");
let states=0,transitions=0,refusals=0,nonterminal=0;
for(const w of widths){
 const first=init(w),queue=[first],seen=new Set([j(first)]);
 while(queue.length){
  const s=queue.shift();states++;
  ck(s.reserve>=0&&s.protectedReturn>=0&&s.spent+s.reserve+s.protectedReturn===5,"token invariant");
  ck(s.inspected=== (s.knownA!==null),"inspection invariant");
  if(s.phase!=="home"){
   nonterminal++;
   const r=act(s,"pilot","return");
   ck(r.phase==="home","return from every nonterminal state");
   for(const role of roles)ck(act(s,role,"return").phase==="home","any available role can request abstract recovery");
   if(s.phase==="junction"||s.phase==="destination")ck(s.protectedReturn===1,"protected token");
  } else ck(act(s,"pilot","advance")===s,"no replay of committed outcome in closed session");
  for(const role of roles)for(const action of actions){
   const t=act(s,role,action);transitions++;
   if(j(t)===j(s))refusals++;
   else if(!seen.has(j(t))){seen.add(j(t));queue.push(t);}
  }
 }
 ck(j(init(w))===j(first),"new rehearsal reproducible from fresh fixture");
}
return {tests,states,transitions,refusals,nonterminal,table,scope:"paper model only; credit predicate permits request in fabricated episode fixture, no award"};

})();
console.log(JSON.stringify({tests:result.tests,states:result.states,transitions:result.transitions,refusals:result.refusals,nonterminal:result.nonterminal,scope:result.scope}));
