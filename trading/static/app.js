"use strict";
const $ = id => document.getElementById(id);
const price = n => n.toFixed(2);
const signed = n => (n > 0 ? "+" : "") + price(n);
const stamp = t => t.slice(0,16).replace("T"," ") + " UTC";
const names = {uptrend:"Uptrend", downtrend:"Downtrend", non_trend:"Non-trend", unavailable:"Insufficient swings"};
const colors = {isolated:"#68788d", short:"#3263d8", medium:"#8b50c6", long:"#b97a11"};
const layers = [...document.querySelectorAll("#layers input")];
let data, journal, position, frame = "five", zoom = 90, pinned, timer, busy = false;
let monitorTimer;
let study;
let picking=false, firstBar=null;
let assessment;
let hit = () => null;

async function request(url, payload) {
  const res = await fetch(url, payload && {
    method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify(payload)
  });
  if (!res.headers.get("content-type")?.includes("application/json")) throw Error("Check the local replay server.");
  const body = await res.json();
  if (!res.ok) throw Object.assign(Error(body.error),{status:res.status});
  return body;
}

function pause() {
  clearInterval(timer);
  timer = null;
  $("play").textContent = "▶ Play";
}

async function run(task) {
  if (busy) return;
  busy = true;
  $("error").hidden = true;
  $("notice").textContent = "";
  try {
    await task();
  } catch (err) {
    pause();
    $("error").hidden = false;
    $("error").textContent = err.message;
  } finally {
    busy = false;
  }
}

const averageColors={ema21:"#007b80",ema55:"#b47100",ema144:"#8752b4"};
const pct=v=>Math.round(v*100)+"%";
const valueOfLine=v=>v==null?"—":price(v);

// Read the recorded first crossing, even if another pivot formed in between.
function levelTrace(f,i) {
  const pivot=f.isolated.find(p=>p.index===i);
  if(!pivot) return null;
  const gap=f.gaps.find(j=>j>i);
  const end=gap??f.bars.length;
  const time=j=>f.bars[j].time.slice(11,16);
  const title=(pivot.kind==="high"?"Resistance ":"Support ")+price(pivot.price)+
    " · Confirmed by "+time(i+1)+" bar";
  for(let j=i+2;j<end;j++) {
    const event=f.candle[j].breaks.find(b=>b.source===i);
    if(!event) continue;
    const closes=[];
    for(let k=j+1;k<Math.min(end,j+4);k++) {
      const update=f.candle[k].follow.find(b=>b.source===i);
      if(update) closes.push("+"+update.bars_since+(update.beyond?" beyond":" on or inside"));
    }
    return {pivot,end:j,text:title+" · First cross "+time(j)+" UTC"+
      (event.closed_beyond?" closed beyond":" wick only")+
      (closes.length?" · Later closes "+closes.join(", "):"")};
  }
  return {pivot,end:end-1,text:title+(gap?" · Uncrossed before gap":" · Uncrossed so far")};
}

function evidence(f,i) {
  const c=f.candle[i], m=f.indicators[i], g=c.geometry;
  const shape=[c.side+" body "+pct(g.body_ratio), "upper wick "+pct(g.upper_wick_ratio),
    "lower wick "+pct(g.lower_wick_ratio), "close at "+pct(g.close_position)];
  if(c.overlap!=null) shape.push("overlap with prior two "+pct(c.overlap));
  const facts=[];
  if(c.inside) facts.push("Inside bar");
  if(c.high_break) facts.push(c.close_above?"Closed above prior high":"Wick above prior high");
  if(c.low_break) facts.push(c.close_below?"Closed below prior low":"Wick below prior low");
  if(c.engulf) facts.push(c.engulf+" body engulf"+(c.same_bar_break?" with extreme break":""));
  if(c.after_engulf) {
    const e=c.after_engulf;
    facts.push("After engulf · "+(e.aligned?"aligned body":"unaligned body")+
      (e.closed_beyond?" closed beyond prior extreme":e.crossed?" pierced prior extreme":" without extreme break"));
  }
  if(c.confirmed) facts.push("Confirmed "+c.confirmed+" from prior bar");
  for(const [role,p] of Object.entries(c.prior_levels))
    facts.push("Prior "+role+" "+price(p.price)+(p.broken!=null?" (crossed)":""));
  if($("imbalances").checked) {
    for(const z of f.zones.filter(z=>z.index===i))
      facts.push(z.kind+" open at cursor "+price(z.lower)+"–"+price(z.upper));
  }
  const panel=$("evidence");
  panel.replaceChildren();
  function add(text,kind) {
    const line=document.createElement("span");
    if(kind) line.className=kind;
    line.textContent=text;
    panel.append(line);
  }
  add(shape.join(" · "));
  if(pinned===i) {
    const trace=levelTrace(f,i);
    if(trace) add(trace.text,"trace");
  }
  if(facts.length) add(facts.join(" · "));
  if($("signals").checked) {
    for(const s of c.signals??[]) {
      const shapes=[s.pattern,s.engulf?"body engulf":"",s.rejection?"rejected prior extreme":""].filter(Boolean);
      add("Signal candidate · "+s.direction+" "+shapes.join(" + "),"trace");
    }
    const outcome={close_beyond:"aligned close beyond · review strength and location",
      wick_only:"wick only · effectiveness unclear",wrong_body:"failed direction test",
      delayed:"inside bar or doji · delayed, no immediate confirmation",no_break:"failed to cross"};
    for(const e of c.entries??[]) {
      add((e.same_bar?"Same bar · "+(e.pattern || "body engulf"):"Next bar after "+f.bars[e.signal].time.slice(11,16))+
        " · "+e.direction+" test of "+price(e.trigger)+" · "+outcome[e.status],"trace");
    }
  }
  const level=e=>e.role+" "+price(e.price)+" ("+f.bars[e.source].time.slice(11,16)+")";
  if(c.breaks.length) {
    const both=new Set(c.breaks.map(e=>e.role)).size>1;
    add("First cross · "+c.breaks.map(e=>level(e)+(e.closed_beyond?" closed beyond":" wick only")).join(" / ")+
      (both?" · Crossing order unknown":""),"trace");
  }
  if(c.follow.length) add("Later closes · "+c.follow.map(e=>level(e)+" +"+e.bars_since+
    (e.beyond?" beyond":" on or inside")).join(" / "));
  if($("averages").checked) {
    const line=document.createElement("span");
    for(const [key,color] of Object.entries(averageColors)) {
      const item=document.createElement("strong");
      item.style.color=color;
      item.textContent=key.toUpperCase()+" "+valueOfLine(m[key])+"   ";
      line.append(item);
    }
    panel.append(line);
  }
  const macd=$("macdReadout");
  macd.innerHTML='MACD 12/26/9 · <strong class="dif">DIF '+valueOfLine(m.dif)+
    '</strong> · <strong class="dea">DEA '+valueOfLine(m.dea)+'</strong>'+
    (m.hist==null?" · Needs 34 consecutive bars":" · Histogram "+price(m.hist))+
    (m.cross?" · DIF crossed "+(m.cross==="up"?"above":"below")+" DEA":"");
  if(m.comparison && $("macd").checked) {
    const x=m.comparison;
    add("New "+x.side+" across completed MACD runs · "+price(x.previous.price)+" → "+price(x.current.price)+
      (x.weaker.length?" · Weaker "+x.weaker.join(", "):" · No weakening")+" · Comparison only","comparison");
    const at=j=>f.bars[j].time.slice(11,16);
    const pair=w=>"Price at "+at(w.price_bar)+" / DIF "+price(w.dif)+" at "+at(w.dif_bar);
    add(pair(x.previous)+" → "+pair(x.current)+" UTC");
  }
}

function inspect(i) {
  const f = data[frame], b = f.bars[i];
  if (!b) {
    $("ohlc").textContent = "";
    $("evidence").textContent=$("macdReadout").textContent="";
    $("explanation").textContent = "Waiting for a completed bar.";
    return;
  }
  evidence(f,i);
  $("ohlc").textContent = b.time.slice(5,16).replace("T"," ") + " UTC    " +
    ["open","high","low","close"].map(k=>k[0].toUpperCase()+" "+price(b[k])).join("    ");
  const notes = [];
  for (const layer of layers.filter(l=>l.checked)) {
    for (const p of f[layer.value].filter(p=>p.index===i)) {
      let basis;
      if (p.basis) {
        basis = " · " + p.basis.replaceAll("_"," ") + " confirmed by " + f.bars[i+1].time.slice(11,16) + " bar";
      } else if (layer.value==="short") {
        basis = " · retained after same-kind and inside-pair checks";
      } else {
        const lower=layer.value==="medium"?"short":"medium";
        const peers=f[lower].filter(v=>v.kind===p.kind);
        const j=peers.findIndex(v=>v.index===i);
        const sign=p.kind==="high"?[" < "," > "]:[" > "," < "];
        basis=" · "+lower+" "+p.kind+"s "+price(peers[j-1].price)+sign[0]+price(p.price)+sign[1]+price(peers[j+1].price);
      }
      notes.push(layer.parentElement.textContent+" "+p.kind+" "+price(p.price)+basis);
    }
  }
  const msg = notes.join(" / ") || (pinned == null ? "Click a candle to inspect or flag a feature." : "Candle pinned. Click again to clear.");
  $("explanation").textContent = pinned == null ? msg : b.time.slice(11,16)+" UTC · "+msg;
}

function plotLines(f,start,x,y,colors) {
  let html="";
  for(const [key,color] of Object.entries(colors)) {
    let path="", move=true;
    for(let i=start;i<f.indicators.length;i++) {
      const v=f.indicators[i][key];
      if(v==null) {move=true;continue;}
      path+=(move?"M":"L")+x(i)+","+y(v);
      move=false;
    }
    html+='<path d="'+path+'" stroke="'+color+'" stroke-width="1.5" fill="none"/>';
  }
  return html;
}

function oscillator(f,start,x,dx,right) {
  const svg=$("oscillator"), mid=svg.clientHeight/2;
  const visible=f.indicators.slice(start);
  const extent=Math.max(.001,...visible.flatMap(m=>[Math.abs(m.dif),Math.abs(m.dea),Math.abs(m.hist)]));
  const y=p=>mid-p/extent*(mid-9);
  let html='<path d="M16,'+mid+'H'+right+'" stroke="#cfd8e6"/>'+
    '<text x="'+(right+9)+'" y="'+(mid+4)+'" fill="#66788e" font-size="11">0</text>';
  for(const m of visible) {
    if(m.hist==null) continue;
    const py=y(m.hist);
    html+='<rect x="'+(x(m.index)-.34*dx)+'" y="'+Math.min(py,mid)+'" width="'+.68*dx+
      '" height="'+Math.abs(py-mid)+'" fill="'+(m.hist>0?"#66c9b6":"#f1a0a9")+'"/>';
    if(m.cross) html+='<circle cx="'+x(m.index)+'" cy="'+y(m.dif)+'" r="3" fill="'+
      (m.comparison?.weaker.length?"#8b50c6":"#25364c")+'"><title>DIF cross '+m.cross+'</title></circle>';
  }
  if(pinned!=null) html+='<path d="M'+x(pinned)+',0v'+mid*2+'" stroke="#778baa" stroke-dasharray="4 3"/>';
  for(const w of pinnedWaves(f)) {
    if(w.dif_bar>=start) html+='<circle cx="'+x(w.dif_bar)+'" cy="'+y(w.dif)+
      '" r="5" fill="none" stroke="#8b50c6" stroke-width="2"/>';
  }
  svg.innerHTML=html+plotLines(f,start,x,y,{dif:"#2358dd",dea:"#cc7400"});
}

function pinnedWaves(f) {
  const pair=$("macd").checked && f.indicators[pinned]?.comparison;
  return pair?[pair.previous,pair.current]:[];
}

// Clip the display only after recognition has run on the entire revealed prefix.
function chart(svg, f, mini=false) {
  const W=svg.clientWidth, H=svg.clientHeight;
  const left=mini?4:16, right=W-(mini?4:76), top=mini?7:24, bottom=H-(mini?7:34);
  if (right<=left || bottom<=top) return;
  const end=f.bars.length, start=Math.max(0,end-(mini?42:zoom)), bars=f.bars.slice(start);
  if (!end) {
    svg.innerHTML='<text x="5%" y="50%" fill="#63758c" font-size="13">Waiting for complete bars</text>';
    if (!mini) {hit=()=>null; $("oscillator").replaceChildren(); inspect(null);}
    return;
  }
  const dx=(right-left)/Math.max(bars.length,12);
  const x=i=>left+(i-start+0.5)*dx;
  const averages=!mini && $("averages").checked;
  const extra=averages?f.indicators.slice(start).flatMap(m=>Object.keys(averageColors)
    .map(k=>m[k]).filter(v=>v!=null)):[];
  const reference=!mini && f.study?.level;
  if(reference) extra.push(reference.price);
  const low=Math.min(...bars.map(b=>b.low),...extra), high=Math.max(low+0.25,...bars.map(b=>b.high),...extra);
  const y=p=>bottom-(p-low)/(high-low)*(bottom-top);
  let html="";
  const line=(x1,y1,x2,y2,c,dash="")=>{
    html+='<line x1="'+x1+'" y1="'+y1+'" x2="'+x2+'" y2="'+y2+'" stroke="'+c+'" stroke-dasharray="'+dash+'"/>';
  };
  const label=(x,y,s,c="#66788e")=>{
    html+='<text x="'+x+'" y="'+y+'" font-size="11" text-anchor="middle" fill="'+c+'">'+s+'</text>';
  };
  const last=bars.at(-1);
  if (!mini) {
    const step=(high-low)/6;
    const tick=[.25,.5,1,2,2.5,5,10,20,25,50,100,200,500].find(t=>t>=step)||Math.ceil(step);
    for(let p=Math.ceil(low/tick)*tick;p<=high;p+=tick) {
      line(left,y(p),right,y(p),"#e8edf4");
      if(Math.abs(y(p)-y(last.close))>18) label(right+37,y(p)+4,price(p));
    }
    for(let i=start;i<end;i+=Math.max(1,Math.ceil(80/dx))) {
      line(x(i),top,x(i),bottom,"#f0f3f8");
      label(Math.max(24,x(i)),H-10,f.bars[i].time.slice(11,16));
    }
    if(pinned!=null) {
      line(x(pinned),top,x(pinned),bottom,"#778baa","4 3");
      const trace=levelTrace(f,pinned);
      if(trace) {
        const py=y(trace.pivot.price);
        line(x(pinned+1),py,x(trace.end),py,"#365778","5 3");
        html+='<circle cx="'+x(trace.end)+'" cy="'+py+'" r="3" fill="#365778"/>';
      }
    }
    if($("imbalances").checked) for(const z of f.zones) {
      if(z.lower>high || z.upper<low) continue;
      const from=x(Math.max(start,z.index)), y1=y(Math.min(high,z.upper));
      html+='<rect x="'+from+'" y="'+y1+'" width="'+(right-from)+'" height="'+
        (y(Math.max(low,z.lower))-y1)+'" fill="'+(z.direction==="uptrend"?"#089981":"#df5061")+
        '" opacity=".14"><title>'+z.kind+' '+price(z.lower)+'–'+price(z.upper)+'</title></rect>';
    }
    if($("macd").checked) oscillator(f,start,x,dx,right);
      if($("selectedMoves").checked) {
        const s=data.strategy, m=frame==="five"?s.correction:s.parent;
        if(m) {
          const from=f.bars.findIndex(b=>b.time===m.start), to=f.bars.findIndex(b=>b.time===m.end);
          if(to>=start && from>=0) {
            const a=x(Math.max(start,from))-dx/2, b=x(to)+dx/2;
            html+='<rect x="'+a+'" y="'+top+'" width="'+(b-a)+'" height="'+(bottom-top)+
              '" fill="#2358dd" opacity=".07"><title>Selected '+(frame==="five"?"correction":"parent")+'</title></rect>';
            if(frame==="thirty") {
              const up=s.bias==="long";
              if(from>=start) label(x(from),y(data.parent_audit.origin_price)+(up?15:-7),"Start","#2255d6");
              label(x(to),y(s.target)+(up?-7:15),"End","#2255d6");
            }
            if(m.defence!=null && m.defence>=low && m.defence<=high)
              line(a,y(m.defence),right,y(m.defence),"#8b50c6","5 3");
          }
        }
        const plan=activeDecision().plan || ($("diagnostics").open && s.plan);
        if(plan && frame==="five") {
          for(const [key,c,level] of [["t1","#00836d",plan.t1],["stop","#c34256",plan.stop],
                ["level","#a06100",s.quality?.obstacle]]) {
            if(level==null || level<low || level>high) continue;
            line(left,y(level),right,y(level),c,"4 4");
            label(left+15,y(level)-4,key.toUpperCase(),c);
          }
        }
      }
    if($("boundaries").checked) for(const fit of f.formations) {
      const first=Math.max(start,fit.start);
      const color=fit.kind==="range"?"#a06100":"#126c94";
      for(const p of [fit.upper,fit.lower]) {
        const at=i=>y(p+fit.slope*(i-fit.start));
        line(x(first),at(first),x(end-1),at(end-1),color,"6 3");
      }
      for(const p of fit.contacts) if(p.index>=start)
        html+='<circle cx="'+x(p.index)+'" cy="'+y(p.price)+'" r="4" stroke="'+color+'" stroke-width="2" fill="white"/>';
    }
  }
  bars.forEach((b,j)=>{
    const center=x(start+j), c=b.close>=b.open?"#079982":"#dd5265", width=Math.max(1,dx*.66);
    line(center,y(b.high),center,y(b.low),c);
    if(!mini && $("signals").checked) {
      const row=f.candle[start+j];
      const qualifies=row.entries?.some(e=>e.status==="close_beyond");
      if(row.signals) html+='<circle cx="'+center+'" cy="'+(top-12)+
        '" r="'+Math.min(2.3,dx*.35)+'" fill="#627ba8"><title>Signal candidate</title></circle>';
      if(qualifies) html+='<path d="M'+center+','+(top-8)+'v6m-3,-3h6" stroke="#1554c4" stroke-width="1.6">'+
        '<title>Aligned close beyond trigger</title></path>';
    }
    if(!mini && $("engulfs").checked && f.candle[start+j].engulf)
      label(center,b.close>b.open?y(b.low)+16:y(b.high)-10,"E",c);
    html+='<rect x="'+(center-width/2)+'" y="'+y(Math.max(b.open,b.close))+'" width="'+width+
      '" height="'+Math.max(1,Math.abs(y(b.open)-y(b.close)))+'" fill="'+c+'"/>';
  });
  if(averages) html+=plotLines(f,start,x,y,averageColors);
  const gaps=f.gaps.filter(i=>i>start);
  for(const i of f.closures??[]) if(i>start)
    line(x(i)-dx/2,top,x(i)-dx/2,bottom,"#52829a","2 5");
  for(const i of gaps) line(x(i)-dx/2,top,x(i)-dx/2,bottom,"#b97a11","3 4");
  for(const key of mini?["short"]:layers.filter(l=>l.checked).map(l=>l.value)) {
    const points=f[key].filter(p=>p.index>=start), c=colors[key];
    if(key!=="isolated") {
      const path=points.map((p,i)=>{
        const move=i===0 || gaps.some(g=>g>points[i-1].index && g<=p.index);
        return (move?"M":"L")+x(p.index)+","+y(p.price);
      }).join(" ");
      html+='<path d="'+path+'" stroke="'+c+'" stroke-width="'+(key==="short"?1.5:2.3)+'" fill="none"/>';
    }
    for(const p of points) {
      const py=y(p.price)+(key==="isolated"?(p.kind==="high"?-8:8):0);
      html+='<circle cx="'+x(p.index)+'" cy="'+py+'" r="'+(mini?2.4:key==="medium"?4.6:3.3)+'" fill="'+c+'" stroke="white"/>';
    }
  }
  if(!mini) {
    for(const w of pinnedWaves(f)) {
      if(w.price_bar>=start) html+='<circle cx="'+x(w.price_bar)+'" cy="'+y(w.price)+
        '" r="7" fill="none" stroke="#8b50c6" stroke-width="2"/>';
    }
    if(reference) {
      const py=y(reference.price);
      // Mark the source pivot and today's reference separately. A full line
      // back to the pivot would imply it was already known at that time.
      if(reference.index>=start) html+='<circle cx="'+x(reference.index)+'" cy="'+py+
        '" r="7" fill="none" stroke="#934b05" stroke-width="2"/>';
      line(right-54,py,right,py,"#934b05","4 2");
      label(right-60,py+4,"D","#934b05");
    }
    const ly=y(last.close);
    line(left,ly,right,ly,"#6686dc","4 4");
    html+='<rect x="'+right+'" y="'+(ly-10)+'" width="70" height="20" rx="4" fill="#2255d6"/>';
    label(right+35,ly+4,price(last.close),"white");
    hit=e=>{
      const index=start+Math.floor((e.clientX-svg.getBoundingClientRect().left-left)/dx);
      return index>=start && index<end ? index : null;
    };
    inspect(pinned??end-1);
  }
  svg.innerHTML=html;
}

function swingReview(f) {
  const item=f.structure?.[$("scale").value];
  $("reviewFrame").textContent=(frame==="five"?"5m":"30m")+" swing review";
  $("leg").textContent=$("crossing").textContent="";
  if(!item?.edges) {
    $("edges").textContent="Waiting for two confirmed highs and lows at this level.";
    return;
  }
  const {edges,leg}=item;
  $("edges").textContent=names[item.state]+" · Last four swings form "+edges.shape+
    " lines. Upper / lower slope "+signed(edges.upper)+" / "+signed(edges.lower)+" pts per bar.";
  if(!leg) {
    $("leg").textContent=item.unresolved?"Unresolved · "+item.unresolved.replaceAll("_"," "):
      "No directional leg selected. Lines alone cannot confirm a range or channel.";
    return;
  }
  const time=i=>f.bars[i].time.slice(11,16);
  $("leg").textContent="Candidate "+leg.direction+" leg · "+time(leg.origin)+" to "+time(leg.extreme)+
    " UTC. Prior opposite pivot "+price(leg.creator_price)+", extreme "+price(leg.price)+".";
  const events={pullback_only:"Pullback · Both boundaries held",sms_confirmed:"SMS · Prior pivot crossed",
    parent_continued:"Continuation · Extreme crossed",bms_confirmed:"BMS · Extreme crossed after pullback",
    pending:"Waiting for the next candle"};
  $("crossing").textContent=events[leg.status]+(leg.event==null?"":" on "+time(leg.event)+" bar");
}

function defenceReading(f) {
  const s=f.study;
  $("rise").disabled=$("fall").disabled=pinned==null || pinned<(f.gaps.at(-1)??0) || !Object.keys(f.structure).length;
  $("clearStudy").disabled=!s;
  const out=$("defenceReading");
  if(!s) {
    out.textContent="Choose an origin in the latest uninterrupted set of bars.";
    return;
  }
  const kind=s.direction==="rise"?"low":"high";
  out.textContent=(s.direction==="rise"?"Rise":"Fall")+" from "+stamp(f.bars[s.origin].time)+". ";
  if(!s.level) {
    out.textContent+="No confirmed medium "+kind+" in this move yet.";
    return;
  }
  const action={close_beyond:"closed beyond",pierce:"pierced and closed back on or inside",
    touch:"touched",no_cross:"did not cross"};
  out.textContent+="D · Latest medium "+kind+" "+price(s.level.price)+" at "+
    stamp(f.bars[s.level.index].time)+". Last bar "+action[s.last_bar]+". Break validity remains open.";
}

function contextReadings(f) {
  const scale=$("scale").value;
  const {correction:p,reversal:r,enclosing}=f.structure[scale]??{};
  const time=i=>f.bars[i].time.slice(11,16);
  const panel=$("readings");
  panel.replaceChildren();
  const add=text=>{
    const line=document.createElement("div");
    line.textContent=text;
    panel.append(line);
  };
  if($("boundaries").checked) for(const fit of f.formations) {
    const label={range:"Range",rising_channel:"Rising channel",falling_channel:"Falling channel"};
    const test={potential:"three reactions",two_sided:"two reactions per side",four_rejections:"four failed excursions after anchors"};
    const delta=fit.slope*(fit.as_of-fit.start);
    add(label[fit.kind]+" candidate from "+time(fit.start)+" · "+test[fit.status]+
      " · Current limits "+price(fit.lower+delta)+" – "+price(fit.upper+delta));
  }
  if(p) add(scale+" pullback from "+time(p.origin)+" · "+(p.active?"active":"ended")+
    " · "+p.form+" · "+p.turns.length+" confirmed counter-turn"+(p.turns.length===1?"":"s")+" · "+p.bars+
    " bars · "+price(p.distance)+" pts ("+pct(p.depth)+" of prior leg)");
  if(enclosing) add("Inside "+enclosing.direction+" · Complex pullback from "+
    time(enclosing.correction.origin)+" · "+enclosing.correction.turns.length+
    " counter-turns within the earlier leg");
  if(r) {
    const fact=i=>i==null?"pending":time(i);
    add(scale+" "+r.direction+" reversal · "+r.status+" · Shift "+time(r.shift)+
      " · Failed retest "+fact(r.failed_retest)+" · New opposite pivot "+fact(r.new_extreme));
    if(r.status!=="expired" && r.return_through_prior!=null && r.return_through_prior<=r.shift)
      add("2B candidate · Returned through the "+time(r.prior)+" extreme at "+
        time(r.return_through_prior)+" · Review speed and creator selection.");
  }
  if($("signals").checked) add("Dot = possible signal · + = aligned close beyond the tested extreme. Inspect a bar for failed and delayed tests.");
  panel.hidden=!panel.childElementCount;
  const cases=f.review.filter(q=>!q.level || q.level===scale);
  $("judgments").hidden=!!monitorTimer || !cases.length;
  $("judgmentTitle").textContent="Needs judgment · "+cases.length+" at current close";
  $("questions").replaceChildren();
  for(const q of cases) {
    const box=document.createElement("div"), button=document.createElement("button");
    box.className="row";
    box.textContent=(q.level?q.level+" ":"")+q.topic+" · "+q.question;
    button.textContent="Assess";
    button.onclick=()=>openReview(q);
    box.append(button);
    $("questions").append(box);
  }
}

function draw() {
  if(!data || $("workspace").hidden) return;
  swingReview(data[frame]);
  contextReadings(data[frame]);
  if(!monitorTimer) defenceReading(data[frame]);
  $("macdReadout").hidden=!$("macd").checked;
  $("oscillator").toggleAttribute("hidden",!$("macd").checked);
  chart($("chart"),data[frame]);
  chart($("overview"),data.thirty,true);
  $("flag").disabled=!data[frame].bars.length;
}

function breakText(name, reading) {
  if(reading.level==null) return name+" · no confirmed level";
  const path=reading.following.map(b=>b?"outside":"inside");
  return [name+" "+price(reading.level),reading.state,
    reading.closed?"first close on "+reading.closed.slice(11,16)+" bar":"",
    path.length?"next closes "+path.join(", "):""].filter(Boolean).join(" · ");
}

function parentEvidence(s,audit) {
  $("parentAudit").hidden=!audit;
  const panel=$("parentEvidence");
  panel.replaceChildren();
  if(!audit) return;
  const points=m=>{
    const c=m.components;
    return "Trend "+c.trend+" · imbalance "+c.imbalance+" · overlap "+c.overlap+" · background "+c.background;
  };
  const missing=[21,55,144].filter((period,i)=>s.parent.averages[i]==null);
  const lines=[points(s.parent),audit.count+" short "+audit.kind+"s · defence "+audit.status,
    audit.bars_at_tip+" completed 30m bars through the extreme"];
  if(missing.length) lines.push("Insufficient history there for EMA "+missing.join(", "));
  if(s.parent.dif==null) lines.push("DIF unavailable there");
  if(s.parent.weaker==null) lines.push("No matching pair of completed MACD waves. Any phase estimate is provisional.");
  record(panel,"Defined move · "+s.parent.estimate+"/10",lines);
  const m=audit.recent;
  $("compareOrigin").hidden=false;
  if(m) {
    record(panel,"Previous four-swing method · "+m.estimate+"/10",[
      "From "+stamp(m.start)+" to "+stamp(m.end),points(m),"Defence "+valueOfLine(m.defence),
      "Comparison only. The strategy uses the defined move."]);
  }
}

$("compareOrigin").onclick=()=>{
  if(busy) return;
  pause();
  $("selectedMoves").checked=true;
  $("thirty").click();
  $("chart").scrollIntoView({block:"center"});
};

function savedReading() {
  const s=data.strategy;
  return journal.reviews.find(r=>{
    if(r.dataset!==data.dataset || r.layer!=="strategy" || r.observed_at!==data.as_of) return false;
    const old=JSON.parse(r.detected);
    return old.workflow && JSON.stringify(old.strategy.selection)===JSON.stringify(s.selection) &&
      old.strategy.parent.start===s.parent?.start && old.strategy.parent.end===s.parent?.end &&
      old.strategy.bias===s.bias;
  });
}

function activeDecision() {
  const saved=savedReading();
  return saved?JSON.parse(saved.detected).workflow:(data.assisted?.workflow || data.workflow);
}

function legEvidence(box,chart,reading) {
  const {macd, momentum:m}=reading;
  const details=document.createElement("details"), title=document.createElement("summary");
  title.textContent=chart+" · MACD and momentum";
  details.className="legEvidence";
  details.append(title);
  const dif=n=>n==null?"unavailable":signed(n);
  function path(label,p) {
    const lines=[p.state+" · "+p.known+"/"+p.samples+" readings · "+p.crossings+" zero crossings"];
    if(p.known) lines.push("First bar "+dif(p.origin)+" · last "+dif(p.last));
    if(p.first) lines.push("First on the move’s side of zero · "+stamp(p.first));
    if(p.deepest) lines.push("Pullback from "+dif(p.peak.dif)+" at "+stamp(p.peak.time)+
      " to "+dif(p.deepest.dif)+" at "+stamp(p.deepest.time));
    if(p.crossings>1) lines.push("Check for repeated crossings around zero.");
    record(details,label,lines);
  }
  path(chart+" DIF through the price extreme",macd.path);
  if(macd.hourly) path("1h DIF · whole hours inside the move",macd.hourly);
  const c=macd.comparison, after=macd.after_tip;
  const lines=[];
  if(after) lines.push("After the extreme · "+after.bars+" more bars · latest DIF "+dif(after.dif)+" at "+stamp(after.time));
  if(c) {
    for(const w of [c.previous,c.current]) {
      lines.push("Price "+price(w.price)+" at "+stamp(w.price_time)+" · DIF "+dif(w.dif)+" at "+stamp(w.dif_time)+
        " · histogram peak "+price(w.peak)+" · area "+price(w.area));
    }
    lines.push("Opposite crossover on bar starting "+stamp(c.confirmed_on));
    if(!c.full_runs_inside) lines.push("Some histogram bars are outside the move.");
  } else lines.push("No confirmed pair of price and DIF extremes for this move.");
  if(reading.short) {
    lines.push("Phase of the selected move · "+reading.phase_reason,
      "Scale on "+chart+" · "+reading.scale_reason);
    for(const level of ["short","medium"]) {
      const swing=reading[level];
      const title=level==="short"?"Short swings":"Medium swings";
      const points=swing.interruptions.map(p=>p.shape+" · "+stamp(p.start)+" to "+stamp(p.resume)+
        " · "+p.turns.length+" counter turns");
      record(details,title+" · "+(swing.form || "unclear")+" · "+swing.pushes+" confirmed pushes",points);
    }
  }
  record(details,"Phase and scale",lines);
  const pts=m.points;
  record(details,"Momentum estimate",[
    "Trend "+pts.trend+" · "+m.aligned+"/"+m.bars+" aligned bodies, "+m.large+" large",
    m.opposing_runs+" opposing runs used as pullbacks",
    m.complex_pullbacks?m.complex_pullbacks+" distinct two-leg pullbacks on the short line"+
      (m.complex_pullbacks>=2?" · −1 included":" · no deduction"):"No two-leg deduction",
    "Imbalance "+pts.imbalance+" · "+m.fvg+" open FVGs · "+m.adjacent+" adjacent gaps excluded",
    "Overlap "+pts.overlap+" · "+(m.overlap==null?"unavailable":pct(m.overlap))+" · range adjustment "+pts.background
  ]);
  box.append(details);
}

function describeDecision(box,w) {
  box.replaceChildren();
  for(const [chart,m] of Object.entries(w.steps)) {
    const move=chart==="30m"?data.strategy.parent:data.strategy.correction;
    const comparison=m.evidence?.macd.comparison;
    const weaker=m.evidence?comparison?.weaker:move?.weaker;
    const lines=["Origin "+stamp(m.origin)+" · "+names[m.direction],
      "Phase "+(m.phase || "unclear")+" · strength "+(m.strength>0?m.strength+"/10 estimate":"ungraded"),
      "Scale "+(m.scale || "unclear")+" · defence "+valueOfLine(m.defence.level)+" · "+m.defence.state,
      weaker==null?"No completed MACD comparison":(!comparison?"MACD":comparison.at_tip?"At the extreme":"Earlier pushes")+
        " · "+(weaker.length?"weaker "+weaker.join(", "):"no measured weakening")];
    if(m.evidence?.short) {
      const e=m.evidence;
      lines.push("Suggested for this move · "+(e.phase || "phase unclear")+" · "+
        (e.scale?e.scale+" scale on "+chart:"scale unclear"));
      if(chart==="5m") lines.push("Correction form · short "+(e.short.form || "unclear")+
        " · medium "+(e.medium.form || "unclear"));
    }
    if(m.counter_move) lines.push(m.counter_move.label+" · "+(m.counter_move.time?stamp(m.counter_move.time):"waiting"));
    else {
      lines.push(pct(move.depth)+" retraced · "+move.turns+" confirmed turns · "+move.ending.evidence);
      if(w.price_turn) lines.push("Review "+w.price_turn.pattern+" · "+w.price_turn.location+" · "+
        stamp(w.price_turn.time)+". This does not establish a defence break.");
      lines.push(m.signal?(m.signal.pattern?m.signal.pattern+" · ":"")+m.signal.outcome.replaceAll("_"," ")+" · trigger "+price(m.signal.trigger):
        w.stage==="5m correction"?"Signal not tested":"No qualifying test");
    }
    record(box,chart+(chart==="30m"?" parent":" correction"),lines);
    if(m.evidence) legEvidence(box,chart,m.evidence);
  }
  if(w.quality) {
    const q=w.quality, t=w.steps["5m"].signal;
    record(box,w.route,["Signal "+pct(q.signal_body)+" body · overlap "+(t.overlap==null?"unclear":pct(t.overlap)),
      (t.same_bar?"Same":"Next")+" bar · entry body "+pct(q.body),
      w.prior_breaks.length+" earlier directional breaks. Check whether they share a key area.",...q.warnings]);
    for(const [chart,v] of Object.entries(w.location)) {
      record(box,chart+" location",["Support "+valueOfLine(v.support)+" · resistance "+valueOfLine(v.resistance),
        "Obstacle before T1 "+valueOfLine(v.obstacle),v.zones.map(z=>z.kind+" "+price(z.lower)+"–"+price(z.upper)).join(" · ") || "No open imbalances"]);
    }
  }
  if(w.plan) {
    const p=w.plan;
    record(box,"Risk · "+p.quantity+" unit",["Close "+price(p.reference)+" · stop "+price(p.stop)+
      " · risk "+price(p.risk_points)+" pts","T1 "+price(p.t1)+" · "+price(p.reward_risk)+"R · projected T2 "+price(p.t2),
      "Next open rechecks risk. Stops can gap. Gross points exclude costs."]);
  }
}

$("diagnostics").ontoggle=()=>{if(data) draw();};

function strategyReading() {
  const s=data.strategy;
  parentEvidence(s,data.parent_audit);
  const w=activeDecision();
  $("route").textContent=w.bias===w.status?w.status:w.bias+" · "+w.status;
  $("why").textContent=(data.assisted && !savedReading()?"With offline judgment · ":"")+w.stage+" · "+w.reason;
  if(data.thirty.closures?.length) $("why").textContent+=" Listed 30m closures so far · "+data.thirty.closures.length+
    ". 5m resets at each break.";
  describeDecision($("steps"),w);
  $("parentNote").hidden=!data.assisted;
  $("parentNote").open=false;
  $("parentReading").replaceChildren();
  if(data.assisted) {
    const a=data.assisted;
    record($("parentReading"),a.reviewer,[Object.values(a.answers).join(" · ") || "Unclear",a.reason,
      "Automatic · "+data.workflow.reason,a.workflow.stage+" · "+a.workflow.reason,a.disclosure]);
  }
  $("moves").replaceChildren();
  for(const [name,m] of [["30m parent",s.parent],["5m correction",s.correction]]) {
    if(!m) continue;
    const lines=[m.start.slice(11,16)+" – "+m.end.slice(11,16)+" UTC · "+m.bars+" bars",
      m.ending?breakText("Medium",m.ending.medium):"Defence "+valueOfLine(m.defence),
      m.weaker==null?"No MACD comparison":m.weaker.length?"Weaker "+m.weaker.join(", "):"No measured weakening"];
    if(m.depth!=null) lines.push(Math.round(m.depth*100)+"% retraced · "+m.turns+" confirmed turns");
    if(m.ending) lines.push(breakText("Inner",m.ending.short),m.ending.evidence);
    record($("moves"),name+" · "+names[m.direction]+" · "+(m.estimate>0?"est. "+m.estimate+"/10":"ungraded"),lines);
  }
  const p=s.plan;
  if(s.quality) {
    const q=s.quality;
    const lines=["Signal body "+pct(q.signal_body)+" · overlap "+
      (s.test.overlap==null?"unknown":pct(s.test.overlap))+" · entry body "+pct(q.body)];
    if(q.obstacle!=null) lines.push("Nearest unbroken level "+price(q.obstacle)+
      " · "+price(Math.abs(p.reference-q.obstacle))+" pts away");
    record($("moves"),s.review_focus,lines);
    if(q.warnings.length) {
      const warning=document.createElement("p");
      warning.className="warning";
      warning.textContent=q.warnings.join(" · ");
      $("moves").append(warning);
    }
  }
  $("levels").hidden=!p;
  if(p) $("levels").textContent=(s.test.pattern?s.test.pattern+" · ":"")+
    (s.test.same_bar?"Same":"Next")+" bar · trigger "+price(s.test.trigger)+
    " · stop "+price(p.stop)+" · T1 "+price(p.t1)+" ("+price(p.reward_risk)+"R at close) · projected T2 "+price(p.t2);
  $("assessSetup").hidden=!w.questions.length || !!monitorTimer;
  $("nextOpen").hidden=$("nextReview").hidden=!data.history_available;
  $("nextOpen").disabled=false;
  $("nextOpen").textContent="Next unresolved in study";
  $("nextReview").disabled=false;
  $("nextReview").textContent="Next parent review";
  $("parentFilter").hidden=$("nextTrigger").hidden=$("studyReport").hidden=!data.history_available;
  $("nextTrigger").disabled=false;
  $("nextTrigger").textContent="Next trigger";
  const saved=savedReading();
  $("decision").hidden=!saved;
  if(saved) $("decision").textContent=saved.issue+" · "+JSON.parse(saved.detected).explanation;
  $("aiFilter").hidden=!data.has_ai_reviews;
  const note=data.ai_review;
  $("aiPanel").hidden=!note;
  $("aiPanel").open=false;
  $("aiNote").replaceChildren();
  $("aiDisclosure").textContent="";
  if(note) {
    record($("aiNote"),"Correction · "+note.correction_end,["Entry quality · "+note.entry_quality,
      note.reason,"Uncertainty · "+note.uncertainty]);
    if(saved) {
      const answers=JSON.parse(saved.detected).answers;
      record($("aiNote"),"Your assessment",["End · "+(answers.correction_end || "Unclear"),
        "Location · "+(answers.location || "Unclear"),saved.reason]);
    }
    $("aiDisclosure").textContent=note.reviewer+" · "+note.disclosure;
  }
}

$("aiPanel").ontoggle=()=>{if($("aiPanel").open) pause();};

let questions;
function formRequest() {
  return {dataset:data.dataset,cursor:data.cursor,trend:data.strategy.selection,
    answers:Object.fromEntries(new FormData($("checklist"))),
    max_points:$("maxPoints").value?Number($("maxPoints").value):null};
}

function showStage(w,answers) {
  $("setupTime").textContent=w.stage+" · "+w.reason;
  $("fields").replaceChildren();
  for(const key of w.questions) {
    const label=document.createElement("label"), select=document.createElement("select");
    const name=document.createElement("span");
    name.textContent=key.replaceAll("_"," ");
    label.append(name);
    select.name=key;
    select.add(new Option("Unclear",""));
    for(const option of questions[key]) select.add(new Option(option,option));
    select.value=answers[key] || "";
    label.append(select);
    $("fields").append(label);
    const suggested=w.suggestions?.[key];
    if(suggested && suggested!==select.value) {
      const use=document.createElement("button");
      use.type="button";
      use.textContent="Use suggestion · "+suggested;
      use.onclick=()=>{
        select.value=suggested;
        select.dispatchEvent(new Event("input",{bubbles:true}));
        use.hidden=true;
      };
      $("fields").append(use);
    }
  }
  $("budget").hidden=w.stage!=="risk";
  $("simulate").hidden=data.instrument!=="MES" || w.status!=="candidate" || data.cursor===data.total;
  describeDecision($("previewResult"),w);
  $("strategyForm").scrollTop=0;
}

$("assessSetup").onclick=()=>run(async()=>{
  pause();
  questions??=await request("/questions");
  const saved=savedReading(), old=saved?JSON.parse(saved.detected):null;
  $("maxPoints").value=old?.workflow.plan?.max_points??"";
  $("basis").value=old?saved.reason:"";
  $("setupError").textContent="";
  showStage(activeDecision(),old?.answers || data.assisted?.answers || {});
  $("strategyForm").showModal();
});
$("dismiss").onclick=()=>$("strategyForm").close();
$("checklist").oninput=e=>{if(e.target.id!=="basis") $("simulate").hidden=true;};
$("preview").onclick=()=>run(async()=>{
  const payload=formRequest();
  $("setupError").textContent="";
  try {showStage(await request("/evaluate",payload),payload.answers);}
  catch(error) {$("setupError").textContent=error.message;}
});
$("checklist").onsubmit=e=>{
  e.preventDefault();
  const action=e.submitter===$("simulate")?"simulate":"strategy";
  run(async()=>{
    try {
      journal=await request("/journal",{...formRequest(),action,reason:$("basis").value});
    } catch(error) {
      $("setupError").textContent=error.message;
      return;
    }
    $("strategyForm").close();
    render();
    if(action==="simulate") showLog(true);
  });
};

for(const id of ["nextReview","nextOpen"]) $(id).onclick=()=>run(async()=>{
  pause();
  const open=id==="nextOpen";
  const next=await request("/next-review?cursor="+data.cursor+(open?"&open=1":""));
  if(next==null) {
    $(id).disabled=true;
    $(id).textContent=open?"No later unresolved reviews":"No later parent reviews";
    return;
  }
  $("diagnostics").open=false;
  await load(next,null);
});

function listCases(report) {
  const mode=$("caseFilter").value;
  const outcomes=mode==="cases" || mode==="screened" || mode==="strategy";
  const rows=outcomes?report[mode]:report.triggers.filter(r=>{
    if(mode==="eligible") return r.eligible;
    if(mode==="missing") return r.screen==="Missing parent defence";
    if(mode==="earlier") return r.parent_audit?.recent?.defence===null && r.parent_audit.status==="inside selection";
    if(mode==="changed") return r.parent_audit?.passes_recent!=null && r.parent_audit.passes_recent!==r.eligible;
    if(mode==="patterns") return r.ending?.pattern;
    return mode==="triggers" || r.review?.note;
  });
  $("caseList").replaceChildren();
  for(const r of rows) {
    const box=document.createElement("div"), link=document.createElement("a");
    box.className="record";
    link.href="/?cursor="+r.cursor+(["missing","earlier","changed"].includes(mode)?"&parent=1":"");
    link.textContent=stamp(r.as_of)+" · "+r.bias;
    box.append(link);
    const line=document.createElement("p");
    line.textContent=outcomes?[r.attempt,r.fill==null?"No fill":"Entry "+price(r.fill),
      r.outcome.replaceAll("_"," "),r.exit_price!=null?"Exit "+price(r.exit_price):"",
      r.points!=null?signed(r.points)+" pts":""].filter(Boolean).join(" · "):
      [r.screen,r.parent_audit?.status,r.ending?.evidence,r.focus,...(r.quality?.warnings || []),
        r.review?.verdict || r.provisional,r.review?.note].filter(Boolean).join(" · ");
    box.append(line);
    $("caseList").append(box);
  }
  if(!rows.length) $("caseList").textContent="No records in this view.";
}

async function showReport() {
  pause();
  const report=await request("/study"), s=report.summary;
  const counts=obj=>Object.entries(obj).map(([k,v])=>v+" "+k.replaceAll("_"," ")).join(" · ");
  $("totals").textContent=s.instrument+" · "+s.bars+" bars · automatic decisions";
  $("workflowStats").textContent=s.workflow?counts(s.workflow.decisions)+" · "+s.workflow.tracked+" strategy simulations"+
    (s.workflow.protection?" · "+s.workflow.protection+" · "+s.workflow.max_points+" pts limit":""):
    "Archived trigger scan. No strategy decisions recorded.";
  $("assistedStats").textContent=s.assisted && Object.keys(s.assisted.stages).length?
    "With offline judgments · "+report.unresolved.length+" of "+report.pending.length+" still open in study · "+
    counts(s.assisted.stages)+" · "+counts(s.assisted.reasons):"";
  const parentStats=rows=>rows.length+" triggers across "+new Set(rows.map(r=>r.setup)).size+" parent moves";
  $("parentCounts").textContent=s.missing_defences?
    "Missing parent defence · "+(counts(s.missing_defences)||"none")+
    ". Defined move · "+parentStats(report.triggers.filter(r=>r.eligible))+
    ". Four swings · "+parentStats(report.triggers.filter(r=>r.parent_audit?.passes_recent))+
    ". Parent MACD comparison available on "+report.triggers.filter(r=>r.macd_comparison).length+" triggers.":"";
  $("endings").textContent=s.endings?"Correction readings · "+counts(s.endings):"";
  $("warnings").textContent=s.warnings?"Entry flags can overlap · "+counts(s.warnings):"";
  const notes=report.triggers.filter(r=>r.review?.note);
  const skipped=report.triggers.filter(r=>(r.review?.verdict || r.provisional)==="Pass").length;
  $("verdicts").textContent="Provisional · "+skipped+" ruled out · "+(report.triggers.length-skipped)+
    " remaining · "+notes.length+" chart notes. These assessments do not filter the outcomes below.";
  const totals=t=>[t.tracked+" tracked",t.filled+" filled",counts(t.outcomes),t.resolved+" resolved",
    t.gross_points!=null?signed(t.gross_points)+" gross points":""].filter(Boolean).join(" · ");
  $("outcomes").textContent="All triggers · "+totals(s);
  const eligible=report.triggers.filter(r=>r.eligible).length;
  $("screenedOutcomes").textContent="Parent estimate ≥5 with defence · "+eligible+" triggers · "+totals(s.parent_checks);
  $("caseFilter").onchange=()=>listCases(report);
  $("caseFilter").value=s.workflow?"strategy":"cases";
  listCases(report);
  $("report").showModal();
}
$("studyReport").onclick=()=>run(showReport);
$("onlyParent").onchange=strategyReading;
$("onlyAi").onchange=strategyReading;
$("nextTrigger").onclick=()=>run(async()=>{
  pause();
  const next=await request("/next-trigger?cursor="+data.cursor+
    ($("onlyParent").checked?"&parent=1":"")+($("onlyAi").checked?"&ai=1":""));
  if(next==null) {
    $("nextTrigger").disabled=true;
    $("nextTrigger").textContent="No further triggers";
    return;
  }
  $("selectedMoves").checked=true;
  await load(next,null);
});
$("dismissReport").onclick=()=>$("report").close();

function trendTools() {
  const s=data.strategy;
  $("trendTools").hidden=!!monitorTimer;
  $("trendTools").classList.toggle("selecting",picking);
  $("pickTrend").textContent=picking?"Cancel":"Define trend";
  $("resetTrend").hidden=picking || !s.selection;
  $("trendStatus").textContent=picking?(firstBar==null?
    "Select the first 30m candle after the last gap.":"Select a later 30m candle. Direction follows the order of the low and high."):
    (s.selection?"Selected":"Automatic")+" · "+(s.parent?
      (s.bias==="long"?"Low to high":"High to low")+" · "+price(data.parent_audit.origin_price)+
      " → "+price(s.target)+" · "+s.parent.start.slice(11,16)+" – "+s.parent.end.slice(11,16)+" UTC":
      "Waiting for a directional move");
}

function render() {
  trendTools();
  strategyReading();
  const {cursor,total,five,thirty}=data;
  const last=five.bars.at(-1);
  $("last").textContent=price(last.close);
  $("change").textContent=signed(last.close-last.open)+" pts · 5m";
  $("asof").textContent=stamp(data.as_of);
  $("source").textContent=data.following ? data.source + (data.stale ? " · Stale" : " · Read-only") : data.source+" replay";
  if(data.following) {
    $("age").textContent="Last close "+Math.floor(data.age/60)+"m "+data.age%60+"s ago."+
      (data.stale?" The market may be closed or the feed may be delayed or disconnected.":"");
  }
  for(const [key,f] of [["parent",thirty],["child",five]]) {
    $(key).textContent=names[f.state];
    $(key).className=f.state;
  }
  $("progress").textContent=cursor+" / "+total;
  $("seek").max=total;
  $("seek").min=position?.entry_bar??1;
  $("seek").value=cursor;
  $("back").disabled=cursor<=Number($("seek").min);
  $("next").disabled=$("play").disabled=cursor===total;
  if(cursor===total) pause();
  $("buy").hidden=$("sell").hidden=!!position;
  $("buy").disabled=$("sell").disabled=cursor===total;
  $("close").hidden=!position;
  $("close").disabled=cursor<=position?.entry_bar;
  $("position").textContent=position ? "1 MES "+position.side+" at "+price(position.entry)+" · "+
    signed((last.close-position.entry)*(position.side==="long"?1:-1))+" pts" : "1 MES · No open position";
  $("reason").placeholder=position?"Why close this trade?":"Why take this trade?";
  $("count").textContent=journal.trades.length+ journal.reviews.length;
  draw();
}

async function load(cursor, selection=study, trend=data?.strategy.selection) {
  if(!journal) journal=await request("/journal");
  let update;
  try {
    const query=new URLSearchParams();
    if(cursor) query.set("cursor",cursor);
    if(selection) query.set("study",JSON.stringify(selection));
    if(trend) query.set("trend",JSON.stringify(trend));
    update=await request("/snapshot?"+query);
  } catch(err) {
    if(trend && cursor!==data.cursor && err.status===400) {
      await load(cursor,null,null);
      $("notice").textContent="Outside the chosen interval’s history. Automatic trend restored.";
      return;
    }
    if(monitorTimer) {
      $("workspace").hidden=true;
      data=null;
    }
    throw err;
  }
  if(update.following || update.waiting) {
    if(!monitorTimer) {
      pause();
      document.title="Trader · MES monitor";
      $("market").textContent="Chart monitor";
      $("monitor").hidden=false;
      $("playback").hidden=$("simulation").hidden=$("flag").hidden=$("defencePanel").hidden=true;
      monitorTimer=setInterval(()=>{if($("log").hidden) run(()=>load());},5000);
    }
    $("waiting").hidden=!update.waiting;
    if(update.waiting) {
      $("waiting").textContent=update.source+" · "+update.waiting+" Checking every 5 seconds.";
      $("workspace").hidden=true;
      data=null;
      return;
    }
    if(data?.dataset!==update.dataset) pinned=null;
    data=update;
    $("workspace").hidden=false;
    render();
    return;
  }
  data=update;
  if(data.instrument==="MNQ") {
    document.title="Trader · MNQ feature review";
    $("instrument").innerHTML="MNQ <span>Micro E-mini Nasdaq-100</span>";
    $("simulation").hidden=true;
    $("practice").hidden=false;
  }
  position=journal.trades.find(t=>t.dataset===data.dataset && t.exit===null);
  if(position && (!cursor || data.cursor<position.entry_bar)) data=await request("/snapshot?cursor="+position.entry_bar);
  study=selection && data[selection.frame].study ? selection : null;
  picking=false;
  firstBar=null;
  pinned=null;
  $("workspace").hidden=!$("log").hidden;
  render();
}

function save(action) {
  pause();
  const review=action==="review", input=$(review?"comment":"reason");
  if(!input.value.trim()) {input.focus();input.required=true;input.reportValidity();return;}
  run(async()=>{
    const payload={dataset:data.dataset,cursor:data.cursor,action,reason:input.value,id:position?.id,study,
      trend:data.strategy.selection,
      frame,layer:$("layer").value,index:pinned,issue:$("issue").value};
    if(review && assessment) Object.assign(payload,{layer:"review",topic:assessment.topic,
      level:assessment.level,direction:assessment.direction,issue:$("verdict").value});
    $("review").close();
    journal=await request("/journal",payload);
    input.value="";
    position=journal.trades.find(t=>t.dataset===data.dataset && t.exit===null);
    render();
    $("notice").textContent=review?"Review saved in Journal.":"Replay trade saved in Journal.";
  });
}

function record(container,title,lines) {
  const box=document.createElement("div");
  box.className="record";
  for(const s of [title,...lines]) {
    const el=document.createElement(box.childElementCount?"p":"strong");
    el.textContent=s;
    box.append(el);
  }
  container.append(box);
}

function showLog(show) {
  pause();
  $("workspace").hidden=show || !data;
  $("waiting").hidden=show || !!data;
  $("log").hidden=!show;
  $("market").classList.toggle("active",!show);
  $("history").classList.toggle("active",show);
  if(!show) {
    if(monitorTimer) run(()=>load());
    else draw();
    return;
  }
  $("simulations").replaceChildren();
  $("trades").textContent=journal.trades.length?"":"No trades recorded.";
  $("reviews").textContent=journal.reviews.length?"":"No reviews recorded.";
  for(const t of journal.trades) {
    const result=t.exit===null?"Open":signed(t.points)+" pts";
    const context=JSON.parse(t.entry_context);
    const lines=[stamp(t.entry_time)+" · Entry "+price(t.entry)+" · "+t.reason,
      "At entry · 30m "+names[context.thirty.state]+" / 5m "+names[context.five.state]];
    if(t.exit!==null) lines.push(stamp(t.exit_time)+" · Exit "+price(t.exit)+" · "+t.exit_reason);
    record($("trades"),"#"+t.id+" · "+t.quantity+" "+t.symbol+" "+t.side+" · "+t.source+" · "+result,lines);
  }
  for(const r of journal.reviews) {
    if(r.layer==="strategy") {
      const result=JSON.parse(r.detected);
      const sim=result.simulation;
      if(sim) record($("simulations"),r.source+" · "+sim.bias+" · "+sim.outcome.replaceAll("_"," "),
        [stamp(r.observed_at)+" · "+sim.route+" · "+sim.attempt,r.reason,
          "Fill "+valueOfLine(sim.fill)+" · stop "+price(sim.plan.stop)+" · T1 "+price(sim.plan.t1),
          "Exit "+valueOfLine(sim.exit_price)+" · "+(sim.points==null?"No assigned result":signed(sim.points)+" pts")]);
      const selections=Object.entries(result.answers).filter(([,v])=>v)
        .map(([k,v])=>k.replaceAll("_"," ")+" · "+v);
      const s=result.strategy;
      record($("reviews"),(result.workflow?"":"Archived assessment · ")+r.issue+" · "+result.explanation+" · "+r.source,
          [stamp(r.observed_at),(s.selection?"Selected":"Automatic")+" · "+stamp(s.parent.start)+" to "+stamp(s.parent.end),
            r.reason,s.correction?.ending?.evidence,
          ...(s.quality?.warnings || []),...selections].filter(Boolean));
      continue;
    }
    const item=r.layer==="review"?JSON.parse(r.detected)[0]:null;
    const title=item?[item.level,item.topic].filter(Boolean).join(" "):r.layer;
    record($("reviews"),r.issue+" "+title+" · "+(r.frame==="five"?"5m":"30m")+" · "+r.source,
      ["Bar "+stamp(r.bar_time)+" · Seen at "+stamp(r.observed_at),item?.question,r.reason].filter(Boolean));
  }
  if(!$("simulations").childElementCount) $("simulations").textContent="No strategy simulations recorded.";
}

$("market").onclick=()=>showLog(false);
for(const direction of ["rise","fall"]) $(direction).onclick=()=>{
  pause();
  run(()=>load(data.cursor,{frame,origin:pinned,direction}));
};
$("clearStudy").onclick=()=>{pause();run(()=>load(data.cursor,null));};
$("history").onclick=()=>run(async()=>{journal=await request("/journal");showLog(true);});
$("buy").onclick=()=>save("long");
$("sell").onclick=()=>save("short");
$("close").onclick=()=>save("close");
function openReview(question) {
  if(busy) return;
  pause();
  assessment=question;
  $("dialogTitle").textContent=question?"Record assessment":"Flag a feature";
  $("layer").hidden=$("issue").hidden=!!question;
  $("verdict").hidden=!question;
  $("verdict").value="Unclear";
  $("comment").value="";
  $("comment").placeholder=question?"What evidence supports your assessment?":"What should appear here?";
  if(question) {
    pinned=question.index;
    if(question.topic==="signal") $("signals").checked=true;
    if(question.topic==="boundaries") $("boundaries").checked=true;
  }
  pinned??=data[frame].bars.length-1;
  draw();
  $("selected").textContent=(frame==="five"?"5m":"30m")+" · "+stamp(data[frame].bars[pinned].time)+
    (question?" · "+question.question:"");
  $("review").showModal();
}
$("flag").onclick=()=>openReview(null);
$("save").onclick=()=>save("review");
$("cancel").onclick=()=>$("review").close();
$("chart").onmousemove=e=>{if(pinned==null) inspect(hit(e)??data[frame].bars.length-1);};
$("chart").onmouseleave=()=>inspect(pinned??data[frame].bars.length-1);
$("pickTrend").onclick=()=>{
  if(busy) return;
  pause();
  if(frame!=="thirty") $("thirty").click();
  picking=!picking;
  firstBar=pinned=null;
  trendTools();
  draw();
};
$("resetTrend").onclick=()=>{pause();run(()=>load(data.cursor,null,null));};
$("chart").onclick=e=>{
  if(busy) return;
  pause();
  const i=hit(e);
  if(picking) {
    if(i==null) return;
    if(i<(data.thirty.gaps.at(-1)??0)) {
      $("trendStatus").textContent="Choose an interval after the last gap or rewind to that session.";
      return;
    }
    if(firstBar==null || i<=firstBar) {
      firstBar=pinned=i;
      trendTools();
      draw();
      return;
    }
    $("selectedMoves").checked=true;
    run(async()=>{
      try {await load(data.cursor,null,[firstBar,i]);}
      catch(err) {
        if(err.status!==400) throw err;
        $("trendStatus").textContent=err.message;
        firstBar=pinned=null;
        draw();
      }
    });
    return;
  }
  pinned=pinned===i?null:i;
  draw();
};
layers.forEach(l=>l.onchange=draw);
$("scale").onchange=()=>{
  const layer=layers.find(l=>l.value===$("scale").value);
  layer.checked=true;
  draw();
};
document.querySelectorAll("#studies input").forEach(l=>l.onchange=draw);
for(const event of ["onmousemove","onmouseleave","onclick"]) $("oscillator")[event]=$("chart")[event];
for(const id of ["five","thirty"]) $(id).onclick=()=>{
  if(busy) return;
  if(frame!==id) {
    picking=false;
    firstBar=null;
    trendTools();
    study=null;
    delete data[frame].study;
  }
  $(frame).classList.remove("active");
  frame=id;
  $(frame).classList.add("active");
  pinned=null;
  draw();
};
$("out").onclick=()=>{zoom=Math.min(Math.max(zoom,data[frame].bars.length),zoom+20);pinned=null;draw();};
$("in").onclick=()=>{zoom=Math.max(10,zoom-20);pinned=null;draw();};
$("back").onclick=()=>{pause();run(()=>load(data.cursor-1));};
$("next").onclick=()=>{pause();run(()=>load(data.cursor+1));};
$("seek").oninput=pause;
$("seek").onchange=()=>run(()=>load(Number($("seek").value)));
$("play").onclick=()=>{
  if(timer) return pause();
  $("play").textContent="Ⅱ Pause";
  timer=setInterval(()=>run(()=>load(data.cursor+1)),700);
};
window.addEventListener("resize",draw);
run(async()=>{
  const params=new URLSearchParams(location.search);
  const cursor=Number(params.get("cursor"));
  if(params.get("parent")==="1") {
    frame="thirty";
    $("five").classList.remove("active");
    $("thirty").classList.add("active");
    $("selectedMoves").checked=true;
    $("parentAudit").open=true;
  }
  await load();
  if(data && (params.get("parent")==="1" || params.get("ai")==="1")) $("diagnostics").open=true;
  $("onlyAi").checked=!!data?.has_ai_reviews && params.get("ai")==="1";
  const trend=params.get("trend");
  if(data && !monitorTimer && trend!==null) {
    if(!/^\d+,\d+$/.test(trend) || !Number.isInteger(cursor) || cursor<Number($("seek").min) || cursor>data.total)
      throw Error("Use a replay cursor and two 30m bar indices for the trend.");
    await load(cursor,null,trend.split(",").map(Number));
  } else if(data && !monitorTimer && Number.isInteger(cursor) && cursor!==data.cursor &&
     cursor>=Number($("seek").min) && cursor<=data.total)
    await load(cursor);
  if(data?.history_available && location.hash==="#study") await showReport();
});
