"""The move lab: a playable page with the character's moves wired to the controls in a scene,
sliders for pace and each move's speed, and a switch to a 12 fps stand-in.

python3 -I move_lab.py SCENE_PREVIEW.html OUT_DIR

SCENE_PREVIEW.html is a page built by spikes/scenery/preview.html (its scene data is reused);
the sprites and hero.json come from build_moves.py, in hero/.
"""
import json, os, shutil, sys



def main(scene_page, out_dir):
    html = open(scene_page).read()
    a = html.index("const S=") + len("const S=")
    b = html.index(";\nconst cv=")
    S = json.loads(html[a:b])
    S.pop("hero", None)
    S["hero"] = {"height": 133, "start": 200}
    meta = json.load(open("hero/hero.json"))
    hero = {"fw": meta["frame_w"], "fh": meta["frame_h"], "ax": meta["anchor_x"], "ay": meta["ground_y"],
            "standH": 297, "belt": 16, "entries": meta["entries"], "starts_at": meta["starts_at"],
            "moves": {k: {"n": v["frames"], "cols": v["cols"], "speed": v.get("speed")} for k, v in meta["moves"].items()}}
    os.makedirs(f"{out_dir}/hero", exist_ok=True)
    for n in hero["moves"]:
        shutil.copy(f"hero/{n}.webp", f"{out_dir}/hero/{n}.webp")
    page = PAGE.replace("__S__", json.dumps(S, separators=(",", ":"))).replace("__HERO__", json.dumps(hero))
    open(f"{out_dir}/index.html", "w").write(page)
    print(out_dir, len(page), "bytes")


PAGE = r"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Krish run test</title>
<meta name="claude:search" content="A playable movement test for a cartoon boy in a side-on village scene. Hold the left or right button to run, let go to stop, and press the other way to turn around. Switch between a smooth 24-frames-a-second run and a 12-frame stand-in, and tune the pace and the speed of each move with sliders, like a platformer feel test.">
<style>
body{margin:0;background:#14161c;color:#e8e6e1;font:15px/1.45 system-ui,sans-serif}
.wrap{max-width:900px;margin:0 auto;padding:12px}
h1{font-size:19px;margin:4px 0}
p{margin:4px 0 10px;color:#aab}
canvas{width:100%;border-radius:8px;display:block;touch-action:none;background:#14161c}
.row{display:flex;gap:8px;flex-wrap:wrap;margin-top:10px}
button{background:#2a2f3a;color:#eee;border:1px solid #444;border-radius:8px;padding:14px 16px;font-size:17px;flex:1;touch-action:none;user-select:none;-webkit-user-select:none}
button.on{background:#e0a84a;color:#1a1408;border-color:#e0a84a;font-weight:600}
.mode button{padding:10px 12px;font-size:15px}
label{display:flex;align-items:center;gap:8px;font-size:14px;color:#bbc;flex:1;min-width:150px}
input[type=range]{flex:1}
output{min-width:3.2em;text-align:right;font:13px ui-monospace,Menlo,monospace;color:#dfc48a}
#hud{font:13px/1.4 ui-monospace,Menlo,monospace;color:#9aa;margin-top:6px;min-height:18px}
</style></head><body><div class="wrap">
<h1>Krish run test</h1>
<p>Hold ◀ or ▶ to run, let go to stop, press the other way to turn. Quick stop and turn use your new clips; full ones are the first takes with the arms-out brace.</p>
<div class="row mode"><button id="m24" class="on">New run · 24 fps</button><button id="m12">Stand-in · 12 fps</button></div>
<div class="row mode"><button id="vq" class="on">Quick stop &amp; turn</button><button id="vf">Full stop &amp; turn</button></div>
<canvas id="c"></canvas>
<div id="hud"></div>
<div class="row"><button id="bl">◀</button><button id="br">▶</button></div>
<div class="row"><label>Pace <input id="pace" type="range" min="0.75" max="1.75" step="0.05" value="1.35"><output id="pace_v"></output></label><label>Start <input id="sps" type="range" min="0.5" max="3" step="0.1" value="2.4"><output id="sps_v"></output></label></div>
<div class="row"><label>Stop <input id="spp" type="range" min="0.5" max="4" step="0.1" value="2.6"><output id="spp_v"></output></label><label>Turn <input id="spt" type="range" min="0.5" max="4" step="0.1" value="2"><output id="spt_v"></output></label></div>
</div>
<script>
const S=__S__;
const HERO=__HERO__;
const cv=document.getElementById('c'),g=cv.getContext('2d');
cv.width=S.view.width;cv.height=S.view.height;
const W=cv.width,H=cv.height,G=S.ground,H0=S.horizon,LW=S.level_width,HC=S.haze.colour;
const sOf=y=>Math.max(.03,(y-H0)/(G-H0));
const A=S.atmosphere||{};const hazeK=S.haze.per_depth,fogA=(A.fog&&A.fog.alpha!=null)?A.fog.alpha:.3,rimA=A.rim!=null?A.rim:.9;
const hazeOf=s=>Math.max(0,Math.min(S.haze.max,(1-s)*hazeK));
const load=src=>{const i=new Image();i.src=src;return i};
const cards=S.cards.map(c=>Object.assign({},c,{imgs:c.frames.map(load),hz:null}));
const props=S.props.map((p,i)=>Object.assign({},p,{imgs:p.frames.map(load),hz:null,ph:i*1.7}));
const sheets={};for(const n in HERO.moves)sheets[n]=load('hero/'+n+'.webp');
const HS=S.hero.height/HERO.standH,FW=HERO.fw,FH=HERO.fh;
const lc=document.createElement('canvas'),lx=lc.getContext('2d');lc.width=FW;lc.height=FH;
function hazed(img,k){const c=document.createElement('canvas');c.width=img.naturalWidth;c.height=img.naturalHeight;const x=c.getContext('2d');x.drawImage(img,0,0);if(k>0){x.globalCompositeOperation='source-atop';x.fillStyle=`rgba(${HC[0]},${HC[1]},${HC[2]},${k})`;x.fillRect(0,0,c.width,c.height)}return c}
function rebuild(){for(const c of cards){if(c.flat)continue;const k=(c.id==='sky'||c.haze===false)?0:hazeOf(c.speed);c.hz=c.imgs.map(i=>hazed(i,k))}
 for(const p of props){p.hz=p.front?p.imgs:p.imgs.map(i=>hazed(i,hazeOf(p.speed)))}}
function tiled(img,sy,sh,dy,speed,camX,dh){const T=img.width||img.naturalWidth,off=-camX*speed;let x=((off%T)+T)%T-T;for(;x<W;x+=T)g.drawImage(img,0,sy,T,sh,x,dy,T+1,dh||sh)}

// controls
const keys={};let bl=false,br=false;
addEventListener('keydown',e=>{keys[e.key.toLowerCase()]=true;if(['arrowleft','arrowright'].includes(e.key.toLowerCase()))e.preventDefault()});
addEventListener('keyup',e=>{keys[e.key.toLowerCase()]=false});
const hold=(id,set)=>{const b=document.getElementById(id);const on=e=>{e.preventDefault();set(true)},off=e=>{e.preventDefault();set(false)};b.addEventListener('pointerdown',on);b.addEventListener('pointerup',off);b.addEventListener('pointerleave',off);b.addEventListener('pointercancel',off);b.addEventListener('contextmenu',e=>e.preventDefault())};
hold('bl',v=>bl=v);hold('br',v=>br=v);
const Lk=()=>keys['arrowleft']||keys['a']||bl,Rk=()=>keys['arrowright']||keys['d']||br;
const val=id=>+document.getElementById(id).value;
let mode='24',moves='quick';
const setMode=m=>{mode=m;document.getElementById('m24').classList.toggle('on',m==='24');document.getElementById('m12').classList.toggle('on',m==='12');st='idle';fpos=0;req=null;phase=0;vx=0};
document.getElementById('m24').onclick=()=>setMode('24');document.getElementById('m12').onclick=()=>setMode('12');
const setMoves=v=>{moves=v;document.getElementById('vq').classList.toggle('on',v==='quick');document.getElementById('vf').classList.toggle('on',v==='full')};
document.getElementById('vq').onclick=()=>setMoves('quick');document.getElementById('vf').onclick=()=>setMoves('full');
for(const id of ['pace','sps','spp','spt']){const i=document.getElementById(id),o=document.getElementById(id+'_v');const show=()=>o.textContent=(+i.value).toFixed(2)+'×';i.addEventListener('input',show);show()}

// Moves and where they join (loop frame indices 0..20 are clip frames 141..161). Each move is
// entered from the loop right after loop frame entries[m].after_loop, at its frame
// entries[m].move_frame; starts_at[m] is the frame where it leaves the run. Speeds come per frame.
const E=HERO.entries,SA=HERO.starts_at,CATCH=2.5,BLEND=.25;
const EXIT={start:{to:'loop',phase:20},turn:{to:'mloop',phase:3},qturn:{to:'mloop',phase:2},stop:{to:'blend'},qstop:{to:'blend'}};
const NI=HERO.moves.idle.n,START_FADE=.1;
const SPD={start:'sps',stop:'spp',qstop:'spp',turn:'spt',qturn:'spt'};
let st='idle',fpos=0,phase=0,face=1,req=null,tReq=0,waitShown=null,lastWait=null,blendT=0,blendFrom='qstop',idlePos=0,startFadeT=-9,startFromIdle=0;
let x=S.hero.start,vx=0,camX=Math.max(0,Math.min(LW-W,x-W/2)),lead=0,t=0;
const vRun=()=>HERO.belt*HS*24*val('pace');  // view px per second: the planted foot's speed, so feet don't slide
function spAt(m,f){const s=HERO.moves[m].speed;if(!s)return 0;const i=Math.max(0,Math.min(s.length-1,f)),a=Math.floor(i),b=Math.min(s.length-1,a+1);return s[a]+(s[b]-s[a])*(i-a)}
function update(dt){
 const w=(Rk()?1:0)-(Lk()?1:0),rate=24*val('pace');
 idlePos+=dt*24;
 const toStart=()=>{st='start';fpos=0;startFadeT=t;startFromIdle=Math.floor(idlePos)%NI};
 if(mode==='12'){const target=w*vRun();vx+=(target-vx)*Math.min(1,dt*12);if(w)face=w;
  if(Math.abs(vx)>30){st='run';phase+=dt*rate}else{st='idle'}x+=vx*dt;return}
 if(st==='idle'){vx=0;if(w){face=w;toStart()}}
 else if(st==='blend'){blendT+=dt;vx=0;if(w){face=w;toStart()}else if(blendT>=BLEND)st='idle'}
 else if(st==='run'){vx=face*vRun();
  if(!req){if(w===0)req=moves==='quick'?'qstop':'stop';else if(w===-face)req=moves==='quick'?'qturn':'turn';if(req){tReq=t;waitShown=null}}
  else if((req==='stop'||req==='qstop')&&w===face)req=null;
  else if((req==='turn'||req==='qturn')&&w!==-face)req=w===0?(moves==='quick'?'qstop':'stop'):null;
  const prev=Math.floor(phase);phase+=dt*rate*(req?CATCH:1);const now=Math.floor(phase);
  if(req&&now!==prev){const e=E[req];for(let i=prev+1;i<=now;i++){if(((i-1)%21+21)%21===e.after_loop){st=req;fpos=e.move_frame+(phase-i)*val(SPD[req])/CATCH;req=null;break}}}
  phase=((phase%21)+21)%21}
 else{fpos+=dt*rate*val(SPD[st]);const n=HERO.moves[st].n;
  vx=face*vRun()*spAt(st,fpos);
  if(SA[st]!=null&&fpos>=SA[st]&&waitShown===null){waitShown=lastWait=t-tReq}
  if(fpos>=n){const o=EXIT[st];
   if(o.to==='loop'){st='run';phase=o.phase}
   else if(o.to==='mloop'){face=-face;st='run';phase=o.phase}
   else if(o.to==='idle'){st='idle'}
   else{blendFrom=st;st='blend';blendT=0;idlePos=0}}}
 x+=vx*dt;
 if(x<40||x>LW-40){x=Math.max(40,Math.min(LW-40,x))}
}
function heroFrame(){
 if(mode==='12')return st==='run'?['loop',Math.min(20,2*Math.floor(phase/2)%22)]:['idle',(2*Math.floor(idlePos/2))%NI];
 if(st==='idle')return['idle',Math.floor(idlePos)%NI];
 if(st==='run')return['loop',Math.floor(phase)%21];
 const n=HERO.moves[st].n;return[st,Math.max(0,Math.min(n-1,Math.floor(fpos)))]}
const pollen=Array.from({length:A.pollen||0},()=>({x:Math.random()*2400,y:H0+Math.random()*(H-H0),s:.35+Math.random()*1.1,p:Math.random()*6}));
function drawPollen(front){g.fillStyle='#fff6d0';for(const p of pollen){if((p.s>1)!==front)continue;const sx=((p.x-camX*p.s+Math.sin(t*.4+p.p)*20)%(W+100)+W+100)%(W+100)-50,sy=p.y+Math.sin(t*.9+p.p)*8;g.globalAlpha=.3+.35*Math.sin(t*1.3+p.p*2);g.beginPath();g.arc(sx,sy,1.2*p.s+.4,0,7);g.fill()}g.globalAlpha=1}
function frameOf(p){const n=p.imgs.length;if(n<2)return 0;const c=Math.floor((t*4+p.ph)%(2*n-2));return c<n?c:2*n-2-c}
function drawProp(p){const i=frameOf(p),im=(p.hz||p.imgs)[i];if(!im)return;const sx=p.x-camX*p.speed;if(sx+p.w<-20||sx-p.w>W+20)return;g.drawImage(im,sx-p.w/2,p.base-p.ay,p.w,p.h)}
function drawSprite(name,k,alpha){const sh=sheets[name],c=HERO.moves[name].cols,sx=(k%c)*FW,sy=Math.floor(k/c)*FH;
 let src=sh,ox=sx,oy=sy;
 if(S.light){lx.globalCompositeOperation='source-over';lx.clearRect(0,0,FW,FH);lx.drawImage(sh,sx,sy,FW,FH,0,0,FW,FH);
  lx.globalCompositeOperation='multiply';const L=S.light.colour,a=S.light.amount;lx.fillStyle=`rgb(${Math.round(255-(255-L[0])*a)},${Math.round(255-(255-L[1])*a)},${Math.round(255-(255-L[2])*a)})`;lx.fillRect(0,0,FW,FH);
  lx.globalCompositeOperation='destination-in';lx.drawImage(sh,sx,sy,FW,FH,0,0,FW,FH);src=lc;ox=0;oy=0}
 g.save();g.globalAlpha=alpha;g.translate(x-camX,G);g.scale(face*HS,HS);if(rimA>0){g.shadowColor=`rgba(255,246,215,${rimA})`;g.shadowBlur=10/HS}
 g.drawImage(src,ox,oy,FW,FH,-HERO.ax,-HERO.ay,FW,FH);g.restore()}
function drawHero(){
 if(mode==='24'&&st==='blend'){const a=Math.min(1,blendT/BLEND),q=HERO.moves[blendFrom].n-1;drawSprite(blendFrom,q,1-a);drawSprite('idle',Math.floor(idlePos)%NI,a);return['blend',q]}
 if(mode==='24'&&st==='start'&&t-startFadeT<START_FADE){const a=(t-startFadeT)/START_FADE,k=Math.max(0,Math.min(HERO.moves.start.n-1,Math.floor(fpos)));drawSprite('idle',startFromIdle,1-a);drawSprite('start',k,a);return['start',k]}
 const[name,k]=heroFrame();drawSprite(name,k,1);return[name,k]}
const hud=document.getElementById('hud');let last=performance.now(),hudT=0;
function frame(now){const dt=Math.min(.05,Math.max(0,(now-last)/1000));last=now;t+=dt;
 update(dt);
 const vr=vRun();lead+=(Math.max(-1,Math.min(1,vx/vr))*W*.145-lead)*Math.min(1,dt*1.2);
 camX+=(Math.max(0,Math.min(LW-W,x-W/2+lead))-camX)*Math.min(1,dt*4);
 g.fillStyle=S.base_colour;g.fillRect(0,0,W,H);
 for(const c of cards){
  if(c.flat){const im=c.imgs[Math.floor(t*c.fps)%c.imgs.length];if(im.complete)for(let r=0;r<c.h;r+=2){const s=sOf(c.top+r+1);tiled(im,r,2,c.top+r,s,camX,2.5);const k=hazeOf(s);if(k>0){g.fillStyle=`rgba(${HC[0]},${HC[1]},${HC[2]},${k})`;g.fillRect(0,c.top+r,W,2)}}}
  else{const im=(c.hz||[])[0];if(im){if(c.feather){const f=c.feather;for(let k=0;k<f;k+=2){g.globalAlpha=(k+2)/(f+2);tiled(im,k,2,c.top+k,c.speed,camX)}g.globalAlpha=1;tiled(im,f,c.h-f,c.top+f,c.speed,camX)}else tiled(im,0,c.h,c.top,c.speed,camX)}}
  for(const p of props)if(!p.front&&p.on===c.id)drawProp(p);
  if(A.fog&&A.fog.after===c.id&&fogA>0){const[y0,y1]=A.fog.y;const gr=g.createLinearGradient(0,y0,0,y1);gr.addColorStop(0,'rgba(245,232,200,0)');gr.addColorStop(.55,`rgba(245,232,200,${fogA+.05*Math.sin(t*.7)})`);gr.addColorStop(1,'rgba(245,232,200,0)');g.fillStyle=gr;g.fillRect(0,y0,W,y1-y0)}
 }
 drawPollen(false);
 const[nm,fk]=drawHero();
 for(const p of props)if(p.front)drawProp(p);
 drawPollen(true);
 if(A.shafts){g.save();g.globalCompositeOperation='lighter';for(const[sx0,w,sp]of A.shafts){const x0=sx0-camX*(sp==null?.5:sp);if(x0+w+160<0||x0>W)continue;const gr=g.createLinearGradient(0,0,0,H);gr.addColorStop(0,'rgba(255,240,200,.10)');gr.addColorStop(1,'rgba(255,240,200,0)');g.fillStyle=gr;g.beginPath();g.moveTo(x0,0);g.lineTo(x0+w,0);g.lineTo(x0+w+160,H);g.lineTo(x0+160,H);g.fill()}g.restore()}
 if(t-hudT>.1){hudT=t;hud.textContent=`${mode} fps · ${mode==='12'?(st==='run'?'run':'stand'):st}${req?' (waiting to '+req+')':''} · frame ${nm} ${fk}`+(lastWait!=null?` · last stop/turn began ${Math.round(lastWait*1000)} ms after the press`:'')}
 requestAnimationFrame(frame)}
const all=[...cards.flatMap(c=>c.imgs),...props.flatMap(p=>p.imgs),...Object.values(sheets)];
Promise.all(all.map(i=>i.decode().catch(()=>{}))).then(()=>{rebuild();requestAnimationFrame(frame)});
// keep the sliders and style across a new version of the page
const hot=window.claude?.hot;
hot?.snapshot?.(()=>({pace:val('pace'),sps:val('sps'),spp:val('spp'),spt:val('spt'),mode,moves}));
function restore(d){d=d||{};for(const k of ['pace','sps','spp','spt'])if(d[k]!=null){const i=document.getElementById(k);i.value=d[k];i.dispatchEvent(new Event('input'))}if(d.mode==='12'||d.mode==='24')setMode(d.mode);if(d.moves==='quick'||d.moves==='full')setMoves(d.moves)}
hot?.ready?hot.ready(restore):restore(hot?.data??{});
</script></body></html>
"""

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
