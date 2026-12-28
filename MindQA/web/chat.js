const $=s=>document.querySelector(s);
const box=$('#messages'), pane=$('#scroll'), input=$('#question'), send=$('form button'), use=$('#model');
let historyPairs=[], rev=0, busy=false, finishReply=null;
function add(parent,tag,value,cls=''){
  const el=document.createElement(tag);el.textContent=value;el.className=cls;parent.append(el);return el;
}
function show(docs=[],focus=false){
  const holder=$('#evidence');holder.replaceChildren();
  $('#count').textContent=docs.length?docs.length+' 条依据':'知识库';
  if(!docs.length){
    add(holder,'p','提问后，这里会显示对应的知识条目。点击回答下方的来源标签，可以回看那一轮的依据。');
    add(holder,'div','资料来自世界卫生组织（WHO）、美国国家精神卫生研究所（NIMH）与英国国家医疗服务体系（NHS）。','leaf');
  }
  docs.forEach((d,i)=>{
    let card=add(holder,'article','');
    add(card,'em','['+(i+1)+']  '+d.org+'  ·  '+d.id);
    add(card,'b',d.label);add(card,'div','摘编自《'+d.title+'》','meta');
    add(card,'p',d.excerpt);
    const a=add(card,'a','查看机构原文 ↗');a.href=d.url;a.rel='noreferrer';a.target='_blank';
    if(d.extra){const link=add(card,'a','　入睡指南 ↗');link.href=d.extra;link.rel='noreferrer';link.target='_blank'}
  });
  if(focus) $('.panel').scrollIntoView({block:'nearest',behavior:'smooth'});
}
function reset(){
  finishReply?.();
  rev++;busy=false;historyPairs=[];box.replaceChildren();$('#follow').replaceChildren();
  $('#welcome').hidden=false;input.value='';send.disabled=false;show();pane.scrollTop=0;
}
// Only reveal text that has already passed the server-side checks. The full
// answer is in history immediately; reading speed never blocks the next turn.
function present(block,r){
  const urgent=['urgent','crisis'].includes(r.status);
  if(urgent)block.classList.add('alert');
  const body=add(block,'p','');
  const complete=()=>{
    body.textContent=r.answer;
    if(r.support){const a=add(block,'a','支持指南 · '+r.support.org+' ↗');a.href=r.support.url;a.target='_blank';a.rel='noreferrer'}
    r.citations.forEach((d,i)=>add(block,'button','['+(i+1)+'] '+d.org+' · '+d.label).onclick=()=>show(r.citations,true));
    suggest(r,block);
  };
  if(urgent||r.status==='medical'||matchMedia('(prefers-reduced-motion: reduce)').matches||document.hidden){
    complete();
    return;
  }
  const chars=Array.from(r.answer);
  const skip=add(block,'button','显示全文','skip');
  body.setAttribute('aria-busy','true');
  let timer, i=0;
  const follow=()=>pane.scrollHeight-pane.scrollTop-pane.clientHeight<60;
  const finish=()=>{
    const atBottom=follow();
    clearTimeout(timer);finishReply=null;skip.remove();
    complete();body.setAttribute('aria-busy','false');
    if(atBottom)pane.scrollTop=pane.scrollHeight;
  };
  const step=()=>{
    if(document.hidden||i>=chars.length){finish();return}
    const atBottom=follow();
    i+=Math.max(1,Math.ceil(chars.length/100));
    body.textContent=chars.slice(0,i).join('');
    if(atBottom)pane.scrollTop=pane.scrollHeight;
    timer=setTimeout(step,/[。！？；，]$/.test(body.textContent)?115:38);
  };
  finishReply=finish;skip.onclick=finish;step();
}
document.addEventListener('visibilitychange',()=>{if(document.hidden)finishReply?.()});
$('#reset').onclick=reset;
function suggest(r,block){
  let area=$('#follow');area.replaceChildren();
  if(r.options?.length){
    const menu=add(block,'div','','choices');
    menu.setAttribute('aria-label','选择或在输入框直接回答');
    for (const option of r.options) {
      const btn=add(menu,'button',option);
      btn.type='button';
      btn.onclick=()=>ask(option);
    }
    return;
  }
  if(r.status!=='answer'||(r.state&&!r.state.startsWith('ref:')))return;
  if(!r.citations.length)return;
  let id=r.citations[0].id[0];
  let suggestions=({L:['那什么时候需要看医生？','睡前刷手机有影响吗？'],A:['那有什么表现？','紧张时如何做呼吸练习？'],D:['那可以怎么治疗？','什么时候需要专业帮助？'],S:['压力影响生活该找谁？','怎么做呼吸练习？']})[id]||['什么时候需要专业帮助？','怎么选咨询师？'];
  suggestions.filter(q=>!historyPairs.some(p=>p.question===q)).forEach(q=>{add(area,'button',q).onclick=()=>ask(q)});
}
async function ask(value){
  let q=value.trim();if(!q||busy)return;
  finishReply?.();
  box.querySelectorAll('.choices').forEach(el=>el.remove());
  const version=rev;busy=true;send.disabled=true;$('#welcome').hidden=true;input.value='';
  $('#follow').replaceChildren();add(box,'div',q,'user');
  const block=add(box,'div','','reply');add(block,'strong','心语');
  let mode=add(block,'span','正在回复…','meta');
  pane.scrollTop=pane.scrollHeight;
  try{
    const response=await fetch('/api/ask',{method:'POST', headers:{'Content-Type':'application/json'},
      body:JSON.stringify({question:q,history:historyPairs.slice(-500),use_model:use.checked})});
    const r=await response.json();if(version!==rev)return;
    if(!response.ok)throw Error(typeof r.detail==='string'?r.detail:'请检查输入长度。');
    mode.textContent=r.mode==='规则'?'':r.mode;
    show(r.citations);
    if(r.status==='clarify'&&!r.citations.length){
      $('#count').textContent='';
      $('#evidence').replaceChildren();
      add($('#evidence'),'p',r.options?.length?'可以选一个接近的回答，也可以直接输入。查到资料时会在这里显示来源。':'可以直接输入你的想法。查到资料时会在这里显示来源。');
    }
    historyPairs.push({question:q,answer:r.answer,state:r.state||''});
    present(block,r);
  }catch(err){if(version===rev){mode.textContent='暂时未能回答';add(block,'p',err instanceof TypeError?'连接失败，请检查本地服务。':err.message);input.value=q}}
  finally{if(version===rev){busy=false;send.disabled=false;pane.scrollTop=pane.scrollHeight;if(!matchMedia('(pointer:coarse)').matches)input.focus({preventScroll:true})}}
}
document.querySelectorAll('.topics button').forEach(b=>b.onclick=()=>ask(b.lastChild.textContent));
$('form').onsubmit=e=>{e.preventDefault();ask(input.value)};
input.onkeydown=e=>{if(e.key==='Enter'&&!e.shiftKey&&!e.isComposing){e.preventDefault();ask(input.value)}};
reset();
fetch('/api/health').then(r=>r.json()).then(r=>{
  use.checked=!!r.model;use.disabled=!r.model;
  $('#state').textContent=r.model?'Qwen3.5 本地模型':'本地资料摘录';
}).catch(()=>$('#state').textContent='服务离线');
