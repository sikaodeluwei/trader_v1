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
let hit = () => null;

async function request(url, payload) {
  const res = await fetch(url, payload && {
    method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify(payload)
  });
  if (!res.headers.get("content-type")?.includes("application/json")) throw Error("Check the local replay server.");
  const body = await res.json();
  if (!res.ok) throw Error(body.error);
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

function inspect(i) {
  const f = data[frame], b = f.bars[i];
  if (!b) {
    $("ohlc").textContent = "";
    $("explanation").textContent = "Waiting for a completed bar.";
    return;
  }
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
  const msg = notes.join(" / ") || (pinned == null ? "Click a candle to inspect or flag a feature." : "No selected feature here. Click again to clear.");
  $("explanation").textContent = pinned == null ? msg : b.time.slice(11,16)+" UTC · "+msg;
}

// Clip the display only after recognition has run on the entire revealed prefix.
function chart(svg, f, mini=false) {
  const W=svg.clientWidth, H=svg.clientHeight;
  if (!W || !H) return;
  const left=mini?4:16, right=W-(mini?4:76), top=mini?7:24, bottom=H-(mini?7:34);
  const end=f.bars.length, start=Math.max(0,end-(mini?42:zoom)), bars=f.bars.slice(start);
  if (!end) {
    svg.innerHTML='<text x="5%" y="50%" fill="#63758c" font-size="13">Waiting for complete bars</text>';
    if (!mini) {hit=()=>null; inspect(null);}
    return;
  }
  const dx=(right-left)/Math.max(bars.length,12);
  const x=i=>left+(i-start+0.5)*dx;
  const low=Math.min(...bars.map(b=>b.low)), high=Math.max(low+0.25,...bars.map(b=>b.high));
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
    if(pinned!=null) line(x(pinned),top,x(pinned),bottom,"#778baa","4 3");
  }
  bars.forEach((b,j)=>{
    const center=x(start+j), c=b.close>=b.open?"#079982":"#dd5265", width=Math.max(1,dx*.66);
    line(center,y(b.high),center,y(b.low),c);
    html+='<rect x="'+(center-width/2)+'" y="'+y(Math.max(b.open,b.close))+'" width="'+width+
      '" height="'+Math.max(1,Math.abs(y(b.open)-y(b.close)))+'" fill="'+c+'"/>';
  });
  const gaps=f.gaps.filter(i=>i>start);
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

function draw() {
  if(!data || $("workspace").hidden) return;
  chart($("chart"),data[frame]);
  chart($("overview"),data.thirty,true);
  $("flag").disabled=!data[frame].bars.length;
}

function render() {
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

async function load(cursor) {
  if(!journal) journal=await request("/journal");
  let update;
  try {
    update=await request("/snapshot"+(cursor?"?cursor="+cursor:""));
  } catch(err) {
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
      $("playback").hidden=$("simulation").hidden=$("flag").hidden=true;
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
  position=journal.trades.find(t=>t.dataset===data.dataset && t.exit===null);
  if(position && (!cursor || data.cursor<position.entry_bar)) data=await request("/snapshot?cursor="+position.entry_bar);
  pinned=null;
  $("workspace").hidden=!$("log").hidden;
  render();
}

function save(action) {
  pause();
  const review=action==="review", input=$(review?"comment":"reason");
  if(!input.value.trim()) {input.focus();input.required=true;input.reportValidity();return;}
  run(async()=>{
    const payload={dataset:data.dataset,cursor:data.cursor,action,reason:input.value,id:position?.id,
      frame,layer:$("layer").value,index:pinned,issue:$("issue").value};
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
    record($("reviews"),r.issue+" "+r.layer+" · "+(r.frame==="five"?"5m":"30m")+" · "+r.source,
      ["Bar "+stamp(r.bar_time)+" · Seen at "+stamp(r.observed_at),r.reason]);
  }
}

$("market").onclick=()=>showLog(false);
$("history").onclick=()=>run(async()=>{journal=await request("/journal");showLog(true);});
$("buy").onclick=()=>save("long");
$("sell").onclick=()=>save("short");
$("close").onclick=()=>save("close");
$("flag").onclick=()=>{
  pause();
  pinned??=data[frame].bars.length-1;
  draw();
  $("selected").textContent=(frame==="five"?"5m":"30m")+" · "+stamp(data[frame].bars[pinned].time);
  $("review").showModal();
};
$("save").onclick=()=>save("review");
$("cancel").onclick=()=>$("review").close();
$("chart").onmousemove=e=>{if(pinned==null) inspect(hit(e)??data[frame].bars.length-1);};
$("chart").onmouseleave=()=>inspect(pinned??data[frame].bars.length-1);
$("chart").onclick=e=>{pause();const i=hit(e);pinned=pinned===i?null:i;draw();};
layers.forEach(l=>l.onchange=draw);
for(const id of ["five","thirty"]) $(id).onclick=()=>{
  $(frame).classList.remove("active");
  frame=id;
  $(frame).classList.add("active");
  pinned=null;
  draw();
};
$("out").onclick=()=>{zoom=Math.min(250,zoom+20);pinned=null;draw();};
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
run(()=>load());
