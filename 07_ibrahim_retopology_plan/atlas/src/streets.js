// Streets, pavements, stairs, and the street on arches.
const onCar=(p,pad=.4)=>CAR.some(s=>{const r=s.c/2+pad,b=s.box||(s.box=boxOf(s.p));return p[0]>b[0]-r&&p[1]>b[1]-r&&p[0]<b[2]+r&&p[1]<b[3]+r&&nearest(p,s.p)<r})
const offRoad=(line,pad)=>{const o=[];let r=[];for(const p of line){if(onCar(p,pad)){if(r.length>1)o.push(r);r=[]}else r.push(p)}if(r.length>1)o.push(r);return o}
// evenly spaced frames with mitred normals, so that a strip has no gaps in its bends
function along(p,step){
 const q=[];walkLine(p,step,(c)=>q.push(c));const e=p[p.length-1];if(!q.length||dist(q[q.length-1],e)>step*.3)q.push(e);else q[q.length-1]=e
 return q.map((c,i)=>{const a=q[Math.max(0,i-1)],b=q[Math.min(q.length-1,i+1)],l=dist(a,b)||1;return {c,n:[-(b[1]-a[1])/l,(b[0]-a[0])/l]}})
}
const upAt=(x,y)=>{const e=1.2,a=(surf(x+e,y)-surf(x-e,y))/(2*e),b=(surf(x,y+e)-surf(x,y-e))/(2*e),l=Math.hypot(a,b,1);return [-a/l,1/l,b/l]}
class Sheet{                                 // a surface laid on the finished level of a street
 constructor(mat,name){this.v=[];this.n=[];this.c=[];this.uv=[];this.mat=mat;this.name=name}
 strip(fr,u0,u1,lift,col,o={}){
  const k=Math.max(1,Math.round(Math.abs(u1-u0)/(o.cell||1.8))),h=tint(col);let s=0;const rows=fr.map((f,i)=>{if(i)s+=dist(f.c,fr[i-1].c);return Array.from({length:k+1},(_,j)=>{const u=lerp(u0,u1,j/k),x=f.c[0]+f.n[0]*u,y=f.c[1]+f.n[1]*u;return {x,y,z:(o.z?o.z(i,u,x,y):surf(x,y))+lift,n:o.flat?[0,1,0]:upAt(x,y),uv:[u/(o.uv||4),s/(o.uv||4)]}})})
  for(let i=1;i<rows.length;i++){if(o.only&&!o.only(i))continue;for(let j=0;j<k;j++){const a=rows[i-1][j],b=rows[i-1][j+1],c=rows[i][j+1],d=rows[i][j];if(o.skip&&o.skip((a.x+c.x)/2,(a.y+c.y)/2))continue
   for(const q of u1>u0?[a,c,b,a,d,c]:[a,b,c,a,c,d]){this.v.push(q.x-CX,q.z-ZB,CY-q.y);this.n.push(...q.n);this.uv.push(...q.uv);this.c.push(h.r,h.g,h.b)}}}
 }
 flush(order=1){if(!this.v.length)return;const g=new T.BufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute(this.v,3));g.setAttribute('normal',new T.Float32BufferAttribute(this.n,3));g.setAttribute('uv',new T.Float32BufferAttribute(this.uv,2));g.setAttribute('color',new T.Float32BufferAttribute(this.c,3));const m=new T.Mesh(g,this.mat);m.receiveShadow=true;m.renderOrder=order;group(this.name).add(m);return m}
}
const roadMats=[]
function roadMaterials(){
 const c=document.createElement('canvas');c.width=c.height=256;const g=c.getContext('2d');g.fillStyle='#e9e9e9';g.fillRect(0,0,256,256);for(let i=0;i<9000;i++){const v=170+rand()*85|0;g.fillStyle='rgb('+v+','+v+','+v+')';g.fillRect(rand()*256,rand()*256,1+rand()*2,1+rand()*2)}
 const a=new T.CanvasTexture(c);a.colorSpace=T.SRGBColorSpace;a.wrapS=a.wrapT=T.RepeatWrapping;a.anisotropy=8
 // stone paving in courses
 const d=document.createElement('canvas');d.width=d.height=256;const q=d.getContext('2d');q.fillStyle='#cfc6b2';q.fillRect(0,0,256,256);for(let r=0;r<8;r++){let x=-(r%2)*20;while(x<256){const w=34+rand()*26,v=226+rand()*29|0;q.fillStyle='rgb('+v+','+(v-3)+','+(v-10)+')';q.fillRect(x+1,r*32+1,w-2,30);x+=w}}
 const b=new T.CanvasTexture(d);b.colorSpace=T.SRGBColorSpace;b.wrapS=b.wrapT=T.RepeatWrapping;b.anisotropy=8
 // granite setts of the main street, and rounded cobbles of the lanes, as in the old town
 const setts=(w,h,base,span,joint,round)=>{const c=document.createElement('canvas');c.width=c.height=256;const g=c.getContext('2d');g.fillStyle=joint;g.fillRect(0,0,256,256)
  for(let r=0;r*h<256;r++){let x=-(r%2)*w/2;while(x<256){const ww=w*(.75+rand()*.5),v=base+rand()*span|0,y=r*h+1;g.fillStyle='rgb('+v+','+(v-2)+','+(v-7)+')';g.beginPath();g.roundRect(x+1,y,ww-2,h-2,round);g.fill();g.fillStyle='rgba(255,255,255,.30)';g.fillRect(x+3,y+1,ww-7,2);x+=ww}}
  const t=new T.CanvasTexture(c);t.colorSpace=T.SRGBColorSpace;t.wrapS=t.wrapT=T.RepeatWrapping;t.anisotropy=8;return t}
 const sett=setts(15,12.8,196,56,'#8d877c',3),cobble=setts(21,18,188,62,'#9a8f7a',8)
 const off=u=>({polygonOffset:true,polygonOffsetFactor:-u,polygonOffsetUnits:-u*2})
 const m=[new T.MeshStandardMaterial({map:a,vertexColors:true,roughness:.88,...off(1)}),new T.MeshStandardMaterial({map:b,vertexColors:true,roughness:.85,...off(2)}),new T.MeshStandardMaterial({vertexColors:true,roughness:.8,...off(3)}),new T.MeshStandardMaterial({map:sett,vertexColors:true,roughness:.78,...off(1)}),new T.MeshStandardMaterial({map:cobble,vertexColors:true,roughness:.82,...off(2)})];roadMats.push(...m);return m
}
const homes=new Map();function inHara(p,r=42){const C=45;if(!homes.size)for(const q of [...D.plots,...D.public]){const k=Math.floor(q.c[0]/C)+','+Math.floor(q.c[1]/C);if(!homes.has(k))homes.set(k,[]);homes.get(k).push(q.c)}
 const i=Math.floor(p[0]/C),j=Math.floor(p[1]/C);for(let a=-1;a<2;a++)for(let b=-1;b<2;b++)for(const c of homes.get(i+a+','+(j+b))||[])if(dist(c,p)<r)return true;return false}
const bollard=(B,p,z)=>{B.post(p,z-.05,.075,.86,'#3d4447',8,.065);B.post(p,z+.81,.1,.07,'#9aa3a6',8,.06)}
function streets(){
 const [tar,pave,paint,sett,cobble]=roadMaterials(),R=new Sheet(tar,'ground'),K=new Sheet(pave,'ground'),L=new Sheet(paint,'ground'),G=new Sheet(sett,'ground'),C=new Sheet(cobble,'ground'),B=new Batch()
 for(const r of D.roads)if(r.w>3){const f=along(r.p,6);R.strip(f,-3,3,.09,'#85868a',{cell:3})}
 for(const s of CAR){
  const f=along(s.p,2),town=f.map(q=>inHara(q.c)),h=s.c/2,w=s.w/2
  if(s.t==='existing')R.strip(f,-h,h,.08,'#8a8a8b');else{G.strip(f,-h,h,.08,'#d3d0ca',{uv:3.2,cell:1.5})
   // a darker course of setts at each side, and bollards between the wheels and the walkers
   for(const t of [-1,1]){G.strip(f,t*(h-.45),t*(h-.08),.095,'#a9a49b',{uv:1.6,cell:.4})
    if(s.t==='main')walkLine(s.p,3.2,(q,a)=>{const p=at(q,a,0,t*(h+.45));if(!onCar(p,.15)&&inHara(p,55))bollard(B,p,surf(...p)+.18)})}}
  const clash=(x,y)=>onCar([x,y],-.12)
  for(const t of [-1,1]){
   if(s.t==='existing'){K.strip(f,t*h,t*(h+1.9),.2,'#e6dcc4',{skip:clash,only:i=>town[i]});R.strip(f,t*h,t*(h+1.3),.05,'#c8b892',{skip:clash,only:i=>!town[i]})}
   else K.strip(f,t*h,t*w,.2,s.t==='main'?'#ece2ca':'#e3d8bd',{skip:clash,z:(i,u,x,y)=>Math.max(surf(x,y),surf(f[i].c[0]+f[i].n[0]*t*h,f[i].c[1]+f[i].n[1]*t*h)-.1)})
   // kerb
   for(let i=1;i<f.length;i++){if(s.t==='existing'&&!town[i])continue;const e=q=>[q.c[0]+q.n[0]*t*h,q.c[1]+q.n[1]*t*h],a=e(f[i-1]),b=e(f[i]);if(clash(...mix(a,b,.5)))continue
    const x=mix(a,b,.5),l=dist(a,b),an=Math.atan2(b[1]-a[1],b[0]-a[0]),za=surf(...a),zb=surf(...b),o=.11*t,c=(q,u,z)=>[q[0]+f[i].n[0]*u,q[1]+f[i].n[1]*u,z]
    B.quad(c(a,-o,za-.05),c(b,-o,zb-.05),c(b,-o,zb+.24),c(a,-o,za+.24),'#d9cfb8');B.quad(c(a,-o,za+.24),c(b,-o,zb+.24),c(b,o,zb+.24),c(a,o,za+.24),'#efe7d3')}
  }
  const ends=i=>onCar(f[i].c,-.5)&&CAR.some(o=>o!==s&&nearest(f[i].c,o.p)<o.c/2+1.5)
  if(s.t==='existing')L.strip(f,-.07,.07,.1,'#f4efe2',{only:i=>i%3===1&&!ends(i),cell:1})
 }
 // the lanes between the houses are cobbled
 for(const s of D.streets)if((s.t==='walk'||s.t==='stair')&&s.g<=18){const f=along(s.p,1.6),town=f.map(q=>inHara(q.c,34));if(town.some(Boolean))C.strip(f,-1.25,1.25,.06,'#e6dcc6',{uv:2.6,cell:.9,only:i=>town[i],skip:(x,y)=>onCar([x,y],.1)})}
 // zebra crossings where stairs and walks meet a street in the quarters
 const done=[];for(const s of D.streets)if(!s.c)for(const e of [s.p[0],s.p[s.p.length-1]]){
  let best=null;for(const o of CAR){if(o.t==='local')continue;for(let i=1;i<o.p.length;i++){const a=o.p[i-1],b=o.p[i],dx=b[0]-a[0],dy=b[1]-a[1],t=clamp(((e[0]-a[0])*dx+(e[1]-a[1])*dy)/(dx*dx+dy*dy||1),0,1),c=[a[0]+dx*t,a[1]+dy*t],d=dist(c,e);if(d<7&&(!best||d<best.d))best={d,c,o,a:Math.atan2(dy,dx)}}}
  if(!best||!inHara(best.c,50)||done.some(q=>dist(q,best.c)<16))continue;done.push(best.c)
  for(let u=-best.o.c/2+.5;u<best.o.c/2-.2;u+=.95){const p=at(best.c,best.a,-1.5,u),q=at(best.c,best.a,1.5,u),n=[-Math.sin(best.a),Math.cos(best.a)];L.strip([{c:p,n},{c:mix(p,q,.5),n},{c:q,n}],-.24,.24,.1,'#f7f3e8',{cell:1})}}
 R.flush(1);G.flush(1);C.flush(2);K.flush(2);L.flush(3);B.flush('ground',false)
}

// level of a stair or path along its length: on the ground, and up a solid flight where it meets a street on arches
// design level a distance d along a stair or path, solved so that it never climbs only to come down again
function designed(s){
 if(!s.z)return null;const at_=[0];for(let i=1;i<s.p.length;i++)at_.push(at_[i-1]+dist(s.p[i-1],s.p[i]))
 return d=>{let i=1;while(i<at_.length-1&&at_[i]<d)i++;return lerp(s.z[i-1],s.z[i],clamp((d-at_[i-1])/(at_[i]-at_[i-1]||1),0,1))}
}
function climbs(s){
 const L=s.p.reduce((n,q,i)=>i?n+dist(q,s.p[i-1]):0,0),e=[[s.p[0],0],[s.p[s.p.length-1],L]].map(([p,at_])=>({z:deckAt(...p,1.5),at:at_})).filter(q=>q.z!==null)
 return (d,z)=>{for(const q of e)z=Math.max(z,q.z-.60*Math.max(0,Math.abs(d-q.at)-6.1));return z}
}
const gutters=[]
function ways(){
 const B=new Batch(),S=new Batch(true),treads=[],rails=[]
 for(const s of D.streets){
  if(s.t==='stair'||s.t==='steps'||(s.t==='trail'||s.t==='walk')&&s.g>18){
   const stair=s.t==='stair',wide=stair?2.5:1.7,lift=climbs(s),plan=designed(s);let k=0
   const level=(q,a,d)=>lift(d,plan?plan(d):Math.max(ground(...q),ground(...at(q,a,0,wide/2)),ground(...at(q,a,0,-wide/2))))
   walkLine(s.p,stair?.38:.6,(q,a,d)=>{
    if(onCar(q,.9))return;const u=at(q,a,1.5,0),v=at(q,a,-1.5,0),z=level(q,a,d),g=Math.abs(ground(...u)-ground(...v))/3,up=z-ground(...q);k++
    if(g>.10||stair||up>.5){const landing=k%26===0,h=Math.max(1.6,up+1.2);treads.push([q[0],q[1],z+.13-h/2,a,landing?1.2:stair?.4:.62,h,landing?wide+.9:wide,landing?'#efe4c8':k%2?'#e6d9ba':'#dccda9'])}
    if(stair&&k%8===0&&g>.14)rails.push([...at(q,a,0,wide/2+.15),z,a])
   })
   if(stair){
    for(const side of [-1,1]){let r=[];const out=()=>{if(r.length>1)S.wallZ(r,.34,.42,'#d9ccad','#eee3c8',.8);r=[]};walkLine(s.p,1.5,(q,a,d)=>{const p=at(q,a,0,side*(wide/2+.25));if(onCar(p,2.2))out();else r.push([...p,lift(d,plan?plan(d):ground(...p))])});out()}
    const f=along(s.p,1.5);let d=0;f.forEach((q,i)=>{if(i)d+=dist(q.c,f[i-1].c);q.z=level(q.c,Math.atan2(-q.n[0],q.n[1]),d)+.2});gutters.push({f,u:wide/2-.28,w:.42,c:0})
   }
  }else if(s.t==='walk'||s.t==='trail'){gutters.push(null)}
 }
 for(const s of CAR)for(const t of [-1,1])gutters.push({f:along(s.p,2),u:t*(s.c/2-.35),w:.55,c:1})
 instanced(treads,new T.BoxGeometry(1,1,1),new T.MeshStandardMaterial({roughness:.9}),'ground')
 rails.forEach(([x,y,z,a],i)=>{B.box([x,y],z+.4,a,.07,.07,.95,KIT.iron);const q=rails[i-1];if(q&&dist(q,[x,y])<4.6)beam(B,[q[0],q[1],q[2]+1.3],[x,y,z+1.3],.07,.07,KIT.iron)})
 // guardrail on the valley side of steep trails
 for(const s of D.streets)if(s.t==='trail'){let last=null;walkLine(s.p,7,(q,a)=>{
  const l=at(q,a,0,1.5),r=at(q,a,0,-1.5),d=Math.abs(ground(...at(q,a,0,5))-ground(...at(q,a,0,-5)))/10
  if(d>.34&&deckAt(...q)===null){const p=ground(...l)<ground(...r)?l:r,z=ground(...p);B.post(p,z-.3,.08,1.35,KIT.timber,5);if(last&&dist(last,p)<9){const m=mix(last,p,.5),an=Math.atan2(p[1]-last[1],p[0]-last[0]);for(const h of [.5,.95])B.quad([...at(last,an,0,.03),last[2]+h],[...at(p,an,0,.03),z+h],[...at(p,an,0,.03),z+h+.1],[...at(last,an,0,.03),last[2]+h+.1],KIT.cedar)}last=[p[0],p[1],z]}else last=null})}
 S.flush('ground');B.flush('ground')
}

// Al-Qanater: open arches through the full width of the street, one of them set over the stream
function viaducts(){
 const S=new Batch(true),P=new Batch(),body='#e3d6b8',ring='#f1e7cf',shade='#c9b993'
 const links=D.streets.filter(s=>!s.c)
 for(const v of D.via){
  const w=v.w+.35,F=v.f.map(([x,y,nx,ny,z])=>({c:[x,y],n:[nx,ny],z}))
  const P3=(A,B,u,o,z)=>{const c=mix(A.c,B.c,u),n=mix(A.n,B.n,u);return [c[0]+n[0]*o,c[1]+n[1]*o,z]}
  for(let k=1;k<F.length;k++){
   const A=F[k-1],B=F[k],span=dist(A.c,B.c),pier=.75/span,top=u=>lerp(A.z,B.z,u)-.12
   let low=1e9;for(const u of [.3,.5,.7])for(const o of [-w,0,w])low=Math.min(low,ground(...P3(A,B,u,o,0)))
   const crown=Math.min(A.z,B.z)-1.25,room=crown-low,open=room>1.9,base=(u,o)=>ground(...P3(A,B,u,o,0))-1.6
   const face=(u0,u1,z0a,z0b,o,c)=>S.quad(P3(A,B,u0,o,z0a),P3(A,B,u1,o,z0b),P3(A,B,u1,o,top(u1)),P3(A,B,u0,o,top(u0)),c)
   if(!open){for(const s of [-1,1])for(let i=0;i<4;i++)face(i/4,(i+1)/4,base(i/4,s*w),base((i+1)/4,s*w),s*w,body);continue}
   const half=.5-pier,rise=Math.min(room*.72,half*span),spring=crown-rise,n=18,arc=i=>{const t=pi*i/n;return [.5-Math.cos(t)*half,spring+Math.sin(t)*rise]},out=i=>{const t=pi*i/n;return [.5-Math.cos(t)*(half+.42/span),spring+Math.sin(t)*(rise+.42)]}
   for(const s of [-1,1]){
    face(0,pier,base(0,s*w),base(pier,s*w),s*w,body);face(1-pier,1,base(1-pier,s*w),base(1,s*w),s*w,body)
    for(let i=0;i<n;i++){const a=arc(i),b=arc(i+1);face(a[0],b[0],a[1],b[1],s*w,body)
     // voussoirs stand a little proud of the wall
     const c=out(i),d=out(i+1),o=s*(w+.07);S.quad(P3(A,B,a[0],o,a[1]),P3(A,B,b[0],o,b[1]),P3(A,B,d[0],o,Math.min(d[1],top(d[0]))),P3(A,B,c[0],o,Math.min(c[1],top(c[0]))),i===n/2||i===n/2-1?'#fbf5e6':i%2?ring:'#e6d9ba')}
    // impost at the springing
    for(const u of [pier,1-pier])S.box(P3(A,B,u,s*(w-.1),0),spring-.18,Math.atan2(B.c[1]-A.c[1],B.c[0]-A.c[0]),.5,.5,.24,ring)
   }
   for(let i=0;i<n;i++){const a=arc(i),b=arc(i+1);S.quad(P3(A,B,a[0],-w,a[1]),P3(A,B,b[0],-w,b[1]),P3(A,B,b[0],w,b[1]),P3(A,B,a[0],w,a[1]),shade)}
   for(const u of [pier,1-pier])S.quad(P3(A,B,u,-w,base(u,-w)),P3(A,B,u,w,base(u,w)),P3(A,B,u,w,spring),P3(A,B,u,-w,spring),'#d3c5a2')
  }
  for(const q of [F[0],F[F.length-1]]){const g=o=>ground(q.c[0]+q.n[0]*o,q.c[1]+q.n[1]*o)-1.5;S.quad([q.c[0]-q.n[0]*w,q.c[1]-q.n[1]*w,g(-w)],[q.c[0]+q.n[0]*w,q.c[1]+q.n[1]*w,g(w)],[q.c[0]+q.n[0]*w,q.c[1]+q.n[1]*w,q.z-.12],[q.c[0]-q.n[0]*w,q.c[1]-q.n[1]*w,q.z-.12],body)}
  // cornice and parapet follow the deck, and open where a stair comes up
  const f=along(v.c.map(c=>c.slice(0,2)),1.5);for(const s of [-1,1])for(let i=1;i<f.length;i++){
   const E=(q,o,h)=>{const x=q.c[0]+q.n[0]*s*o,y=q.c[1]+q.n[1]*s*o;return [x,y,(deckAt(q.c[0],q.c[1])??surf(q.c[0],q.c[1]))+h]},a=f[i-1],b=f[i]
   S.quad(E(a,w,-.35),E(b,w,-.35),E(b,w+.22,-.1),E(a,w+.22,-.1),ring);S.quad(E(a,w+.22,-.1),E(b,w+.22,-.1),E(b,w+.22,.14),E(a,w+.22,.14),ring);S.quad(E(a,w+.22,.14),E(b,w+.22,.14),E(b,w-.5,.14),E(a,w-.5,.14),ring)
   const m=mix(a.c,b.c,.5);if(links.some(l=>touches(l.p,[m[0]-9,m[1]-9,m[0]+9,m[1]+9])&&nearest([m[0]+a.n[0]*s*w,m[1]+a.n[1]*s*w],l.p)<2.3))continue
   S.quad(E(a,w+.1,.14),E(b,w+.1,.14),E(b,w+.1,1.05),E(a,w+.1,1.05),body);S.quad(E(a,w-.24,.14),E(b,w-.24,.14),E(b,w-.24,1.05),E(a,w-.24,1.05),body);S.quad(E(a,w-.3,1.05),E(b,w-.3,1.05),E(b,w+.16,1.05),E(a,w+.16,1.05),'#f6eedb')}
 }
 // stone spouts at every pier: the rain of the street falls clear of the wall into the wadi
 for(const v of D.via)v.f.forEach(([x,y,nx,ny,z],i)=>{if(!i||i===v.f.length-1)return;for(const s of [-1,1]){const w=v.w+.3,q=[x+nx*s*w,y+ny*s*w];if(z-ground(...q)<2)continue;S.box([q[0]+nx*s*.4,q[1]+ny*s*.4],z-.25,Math.atan2(ny*s,nx*s),1.1,.36,.3,ring);spouts.push([q[0],q[1],nx*s,ny*s,z-.1])}})
 S.flush('buildings');P.flush('buildings')
}
function beam(S,a,b,t,h,k){const s=Math.atan2(b[1]-a[1],b[0]-a[0]),c=(q,u,z)=>[...at(q,s,0,u),q[2]+z],A=[c(a,-t/2,0),c(a,t/2,0),c(a,t/2,h),c(a,-t/2,h)],B=[c(b,-t/2,0),c(b,t/2,0),c(b,t/2,h),c(b,-t/2,h)];for(let i=0;i<4;i++){const j=(i+1)%4;S.quad(A[i],B[i],B[j],A[j],k)}S.quad(...A,k);S.quad(...B,k)}
