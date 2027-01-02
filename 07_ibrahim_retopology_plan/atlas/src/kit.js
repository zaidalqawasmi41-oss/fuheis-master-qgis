// Stairs, lanes, bridges, kiosks, lookouts, street furniture and people.
// The kiosk, pergola lounge, footbridge, guardrail, stepped-walk and walk-tour ideas come from the
// procedural kit of the Zone 03 page (zone3_3d.html in this repository); rebuilt here in merged geometry.
const KIT={stone:'#dcd3c0',stoneDark:'#b3a88f',timber:'#7c4a26',cedar:'#a86934',violet:'#5a3d99',violetLight:'#7d63bd',lantern:'#f7c35a',glass:'#8fb8c4',pv:'#1e3a5f',iron:'#3a4144'}

function walkLine(p,step,fn){                // evenly spaced frames along a line
 let s=0,next=0;for(let i=1;i<p.length;i++){const a=p[i-1],b=p[i],l=dist(a,b),ang=Math.atan2(b[1]-a[1],b[0]-a[0]);while(next<=s+l){const t=(next-s)/(l||1);fn(mix(a,b,clamp(t,0,1)),ang,next);next+=step}s+=l}
}
function instanced(list,geo,mat,name,cast=true){
 if(!list.length)return;const m=new T.InstancedMesh(geo,mat,list.length),o=new T.Object3D()
 list.forEach(([x,y,z,a,sx,sy,sz,c],i)=>{o.position.copy(W(x,y,z));o.rotation.set(0,a,0);o.scale.set(sx,sy,sz);o.updateMatrix();m.setMatrixAt(i,o.matrix);if(c)m.setColorAt(i,tint(c))})
 m.castShadow=cast;m.receiveShadow=true;group(name).add(m);return m
}

function pergola(B,c,z,a,w,d,ribs,h=2.9){
 for(const x of [-.46,.46])for(const y of [-.42,.42])B.box(at(c,a,x*w,y*d),z,a,.2,.2,h,KIT.timber)
 for(const y of [-.42,.42])B.box(at(c,a,0,y*d),z+h,a,w,.18,.22,KIT.timber)
 for(let i=0;i<ribs;i++)B.box(at(c,a,(i/(ribs-1)-.5)*w*.96,0),z+h+.22,a,.1,d,.16,KIT.cedar)
}
function kiosk(B,c,z,a,style){
 B.box(c,z-2.2,a,5.4,4.2,2.3,KIT.stoneDark);B.box(c,z+.1,a,5.8,4.6,.14,KIT.timber)
 if(style==='vault'){for(const s of [-1,1])B.box(at(c,a,0,s*1.75),z+.24,a,3.4,.5,2.2,KIT.stone);B.box(at(c,a,-1.5,0),z+.24,a,.4,3.4,2.2,KIT.stone)
  const n=10;for(let i=0;i<n;i++){const p=t=>[Math.cos(t)*2.05,2.4+Math.sin(t)*1.5],A=p(pi*i/n),C=p(pi*(i+1)/n),f=(u,q)=>[...at(c,a,u,q[0]),z+q[1]];B.quad(f(-1.9,A),f(1.9,A),f(1.9,C),f(-1.9,C),KIT.violet)}
  B.box(at(c,a,-1.25,0),z+1.1,a,.1,2.2,1.1,KIT.lantern);B.box(at(c,a,1.35,0),z+.24,a,.5,3,.95,KIT.cedar)}
 else{for(const x of [-1.8,1.8])for(const y of [-1.5,1.5])B.box(at(c,a,x,y),z+.24,a,.2,.2,2.7,KIT.timber);B.box(at(c,a,-.4,0),z+.24,a,2.4,2.6,2.1,KIT.cedar);B.box(at(c,a,.86,0),z+1.2,a,.1,2.1,.9,KIT.lantern)
  for(const s of [-1,1]){const f=(u,v,h)=>[...at(c,a,u,v),z+h];B.quad(f(-2.5,0,2.95),f(2.5,0,2.95),f(2.5,s*2.2,3.5),f(-2.5,s*2.2,3.5),s>0?KIT.violet:KIT.violetLight)}}
}
// shared ground of the grove houses: a domed oven, a long table and seats in the shade
function commons(S,B,c,z,a){
 S.post(c,z-1.2,4.6,1.28,'#d9cba8',16);const o=at(c,a,-2.6,1.2);S.post(o,z+.05,1.05,.8,'#cbb78c',10);S.post(o,z+.85,1.05,.45,'#c9ad7c',10,.85);S.post(o,z+1.3,.85,.35,'#c9ad7c',10,.25);B.box(at(o,a,.98,-.1),z+.85,a,.14,.6,.45,'#2b2119');S.box(at(o,a,-.3,0),z+1.4,a,.35,.35,1,'#d9cba8')
 B.box(at(c,a,1.1,-.6),z+.68,a,.95,3.4,.1,KIT.cedar);for(const v of [-1.3,1.3])B.box(at(c,a,1.1,-.6+v),z+.05,a,.7,.12,.65,KIT.timber);for(const u of [.2,2])B.box(at(c,a,u,-.6),z+.42,a,.34,3.2,.08,KIT.cedar)
 S.post(at(c,a,-2.2,-2),z,.7,.8,'#eee4cb',10);B.post(at(c,a,-2.2,-2),z+.78,.5,.05,'#37545a',10);for(let i=0;i<7;i++)S.box(at(c,a+2.2+i*.34,4.1,0),z+.05,a+2.2+i*.34,.55,1.35,.45,'#e6d9ba')
 for(let i=0;i<3;i++)person(B,at(c,a,i%2?.15:2.05,-1.7+i*1.1),z-.2,0)
}
// one timber room at each cabin group: meals, bedding, the cart stop
function lodge(S,B,c,z,a){
 S.box(c,z-2.4,a,11,7.4,2.5,'#cfc09a');B.box(c,z+.1,a,11.4,7.8,.12,'#b5895a');S.box(at(c,a,-2.2,.4),z+.2,a,5.4,5,2.9,'#dccca6');const p=(u,v,h)=>[...at(c,a,u,v),z+h];G_.quad(p(-4.4,-2.13,.35),p(0,-2.13,.35),p(0,-2.13,2.8),p(-4.4,-2.13,2.8),'#2f434c')
 for(const u of [-5.2,.9,5.2])for(const v of [-3.4,3.4])B.box(at(c,a,u,v),z+.2,a,.2,.2,3.1+(v<0?.5:0),KIT.timber);B.quad(p(-6.1,-4.3,3.95),p(6.1,-4.3,3.95),p(6.1,4.1,3.2),p(-6.1,4.1,3.2),KIT.violet);B.quad(p(-6.1,-4.3,3.8),p(6.1,-4.3,3.8),p(6.1,4.1,3.05),p(-6.1,4.1,3.05),'#c79a67');for(const s of [-1,1])B.quad(p(s*6.1,-4.3,3.8),p(s*6.1,4.1,3.05),p(s*6.1,4.1,3.2),p(s*6.1,-4.3,3.95),KIT.timber);B.quad(p(-6.1,-4.3,3.8),p(6.1,-4.3,3.8),p(6.1,-4.3,3.95),p(-6.1,-4.3,3.95),KIT.timber)
 B.box(at(c,a,3.1,0),z+.9,a,1,3.4,.1,KIT.cedar);for(const u of [2.2,4])B.box(at(c,a,u,0),z+.6,a,.34,3.2,.08,KIT.cedar);B.box(at(c,a,3.1,0),z+2.6,a,.3,.3,.35,KIT.lantern);person(B,at(c,a,2.2,.6),z,a);person(B,at(c,a,4.1,-.7),z,a)
}
function person(B,c,z,a,k){B.post(c,z,.17,.82,choice(['#33424f','#54483c','#6b6255']),5,.2);B.post(c,z+.8,.24,.62,k||choice(['#b5573a','#d8b45a','#5d7f8c','#efe9da','#7d5c86','#5f7f5a','#a33f3c']),6,.17);B.post(c,z+1.45,.12,.25,choice(['#c99b78','#a97650','#d8b08e']),6)}

function places(){
 const B=new Batch(),S=new Batch(true)
 for(const p of D.places){
  const c=[p.x,p.y],a=p.a*rad,z=p.z
  if(p.k==='footbridge'){                      // stone arch over the wadi channel
   const L=12,w=2.6,n=12,f=(u,v,h)=>[...at(c,a,u,v),h],zu=t=>lerp(ground(...at(c,a,-L/2,0)),ground(...at(c,a,L/2,0)),t)+Math.sin(pi*t)*1.15+.35,zl=t=>lerp(ground(...at(c,a,-L/2,0)),ground(...at(c,a,L/2,0)),t)-1.1+Math.sin(pi*t)*2
   for(let i=0;i<n;i++){const t=i/n,t2=(i+1)/n,u=(t-.5)*L,u2=(t2-.5)*L;S.quad(f(u,-w/2,zu(t)),f(u2,-w/2,zu(t2)),f(u2,w/2,zu(t2)),f(u,w/2,zu(t)),'#efe5cb')
    for(const s of [-1,1]){const v=s*w/2;S.quad(f(u,v,zl(t)),f(u2,v,zl(t2)),f(u2,v,zu(t2)+.75),f(u,v,zu(t)+.75),'#dccfae');S.quad(f(u,v,zu(t)+.75),f(u2,v,zu(t2)+.75),f(u2,v-s*.28,zu(t2)+.75),f(u,v-s*.28,zu(t)+.75),'#f1e8d2')}}
  }else if(p.k==='belvedere'){S.post(c,z-3,4.6,3.25,'#d8caa8',14);for(let i=-4;i<=4;i++)B.box(at(c,a+i*.27,4.35,0),z+.25,a+i*.27,.09,.09,1,KIT.iron);for(let i=-4;i<4;i++){const q=at(c,a+(i+.5)*.27,4.3,0);B.box(q,z+1.2,a+(i+.5)*.27+pi/2,1.22,.09,.08,KIT.cedar)}
   pergola(B,at(c,a,-1.4,0),z+.25,a,3.2,5,9);B.box(at(c,a,-2.4,0),z+.25,a,.5,4,.46,KIT.stone);person(B,at(c,a,2.9,-.8),z+.25,a);person(B,at(c,a,2.8,.3),z+.25,a)
  }else if(p.k==='watchtower'){                // qasr: round dry-stone field tower
   S.post(c,z-1,3,4.6,'#d9cba8',16,2.55);S.post(c,z+3.6,2.75,.35,'#efe4c8',16);S.post(c,z+3.95,1.7,2.2,'#dfd2b1',14,1.5);S.post(c,z+6.1,1.75,.25,'#efe4c8',14);B.box(at(c,a,2.78,0),z,a,.3,1,1.9,'#5b4331');B.box(at(c,a,1.55,0),z+4.3,a,.2,.7,1.2,'#3b4a4c')
   for(let i=0;i<10;i++)S.box(at(c,a+.6+i*.2,2.95,0),z+i*.36-.4,a+.6+i*.2,1,.75,.36,'#e6d9ba')
  }else if(p.k==='lounge'){S.box(c,z-1.6,a,6.4,5,1.75,'#d8caa8');pergola(B,c,z+.15,a,5.6,4.2,12);for(const s of [-1,1])S.box(at(c,a,0,s*1.5),z+.15,a,4,.5,.45,KIT.stone);B.box(c,z+.15,a,1.1,.8,.5,KIT.cedar);B.post(at(c,a,0,0),z+2.5,.18,.3,KIT.lantern,8);person(B,at(c,a,.8,1.1),z+.15,a)
  }else if(p.k==='fountain'){S.post(c,z,2.6,.55,'#eee4cb',10);B.post(c,z+.5,2.2,.08,'#4f9aa8',10);S.post(c,z,.45,1.6,'#e6d9ba',8,.3);S.post(c,z+1.55,.9,.18,'#efe5cb',10)
  }else if(p.k==='cistern'){S.post(c,z,1,.85,'#eee4cb',10);B.post(c,z+.82,.74,.06,'#37545a',10);for(const s of [-1,1])B.box(at(c,a,0,s*.95),z+.3,a,.12,.12,1.9,KIT.timber);B.box(c,z+2.15,a,.12,2.1,.12,KIT.timber);B.box(c,z+1.5,a,.3,.3,.35,'#8a6a42')
  }else if(p.k==='commons')commons(S,B,c,z,a)
  else if(p.k==='lodge')lodge(S,B,c,z,a)
  else if(p.k==='kiosk')kiosk(B,c,z,a,p.n.startsWith('Olive')?'timber':'vault')
  else if(p.k==='bus_stop'){B.box(at(c,a,0,0),z+.05,a,1.5,3.8,.12,'#d9cdb0');for(const s of [-1.6,1.6])B.box(at(c,a,-.5,s),z,a,.12,.12,2.5,KIT.iron);B.box(at(c,a,0,0),z+2.5,a,1.9,4.2,.12,KIT.violet);B.box(at(c,a,-.55,0),z+.6,a,.05,3.1,1.7,KIT.glass);B.box(at(c,a,-.2,0),z+.5,a,.5,2.6,.1,KIT.cedar);person(B,at(c,a,.5,1),z,a)
  }else if(p.k==='playground'){for(const [x,y,h,k] of [[-2,-1,2.2,'#c4573b'],[1,1.4,1.6,'#d9a53c'],[2,-1.6,1.1,'#4e8c95']]){const q=at(c,a,x,y);for(const i of [-.6,.6])for(const j of [-.6,.6])B.box(at(q,a,i,j),z,a,.12,.12,h+1,KIT.timber);B.box(q,z+h,a,1.5,1.5,.14,k);B.quad([...at(q,a,.7,-.4),z+h],[...at(q,a,.7,.4),z+h],[...at(q,a,.7+h*1.3,.4),z+.1],[...at(q,a,.7+h*1.3,-.4),z+.1],k)}for(let i=0;i<5;i++)person(B,at(c,rand()*tau,2+rand()*3,0),z,0)
  }else if(p.k==='theatre'){for(let i=0;i<26;i++){const q=at(c,rand()*tau,4+rand()*15,0),s=D.slabs.find(s=>s.k==='tier'&&inside(q,s.r[0]));if(s)person(B,q,s.z,0)}}
 }
 for(const f of D.furniture){const c=[f.x,f.y],a=f.a*rad,z=f.z
  if(f.k==='bench')bench(S,B,c,z,a)
  else if(f.k==='lamp'){let best=null;for(const s of CAR)for(let i=1;i<s.p.length;i++){const u=s.p[i-1],v=s.p[i],dx=v[0]-u[0],dy=v[1]-u[1],t=clamp(((c[0]-u[0])*dx+(c[1]-u[1])*dy)/(dx*dx+dy*dy||1),0,1),q=[u[0]+dx*t,u[1]+dy*t],d=dist(c,q);if(!best||d<best.d)best={d,q}}
   streetLamp(B,c,z,best?Math.atan2(c[0]-best.q[0],best.q[1]-c[1]):a)}
  else if(f.k==='pergola')pergola(B,c,z,a,7,3.6,15)
  else if(f.k==='cafe'){for(const [x,y] of [[0,0],[2.6,.6],[-2.4,.9]]){const q=at(c,a,x,y);B.post(q,z,.5,.06,KIT.iron,8);B.post(q,z,.05,2.5,KIT.iron,5);B.post(q,z+.72,.45,.06,KIT.cedar,8);B.post(q,z+2.1,1.5,.55,choice(['#c96f45','#e8d9b5','#7d966b']),8,.05);for(let i=0;i<3;i++)person(B,at(q,i*2.1+x,.95,0),z-.28,0)}}
  else if(f.k==='stall'){B.box(c,z,a,2.6,1.3,.9,KIT.cedar);for(const x of [-1.2,1.2])for(const y of [-.6,.6])B.box(at(c,a,x,y),z,a,.08,.08,2.4,KIT.timber);B.box(c,z+2.4,a,3,1.9,.1,choice(['#b5573a','#d9b25c','#6f8f6a','#efe4c8']));B.box(c,z+.9,a,2.3,1,.18,choice(['#c9502e','#8a9a3c','#d9932f']));person(B,at(c,a,.3,-1.3),z,a)}
 }
 // solar shade over the park-once court, after the tracker rows of Zone 03
 for(const s of D.slabs.filter(s=>s.k==='parking')){const r=s.r[0],i=dist(r[0],r[1])>dist(r[1],r[2])?0:1,a=Math.atan2(r[i+1][1]-r[i][1],r[i+1][0]-r[i][0]),c=centre(r),L=dist(r[i],r[i+1]),w=s.r[0].length>3?dist(r[(i+1)%4],r[(i+2)%4]):14
  for(let u=-L/2+3;u<L/2-2;u+=5.2)for(const v of [-1,1]){const q=at(c,a,u,v*(w/2-2.6));if(!inside(q,r))continue;B.box(at(q,a,0,v*2),s.z,a,.18,.18,3.2,KIT.iron);const f=(x,y,h)=>[...at(q,a,x,y*v),s.z+h];B.quad(f(-2.5,-2.5,2.7),f(2.5,-2.5,2.7),f(2.5,2.5,3.5),f(-2.5,2.5,3.5),KIT.pv)}}
 // people on the squares and in the courtyards
 const crowd=(list,n)=>{for(const s of list){const r=s.r[0]||s.r,A=Math.min(...r.map(p=>p[0])),C=Math.min(...r.map(p=>p[1])),E=Math.max(...r.map(p=>p[0])),F=Math.max(...r.map(p=>p[1]));for(let i=0;i<n;i++){const q=[lerp(A,E,rand()),lerp(C,F,rand())];if(inside(q,r))person(B,q,s.z,0)}}}
 crowd(D.slabs.filter(s=>s.k==='paving'),16);crowd(D.slabs.filter(s=>s.k==='court'),5)
 S.flush('details');B.flush('details');G_.flush('details')
}

// moving: people on the paths, a few cars and the shuttle on the streets
const movers=[]
function traffic(){
 const graph=new Map(),K=p=>Math.round(p[0]/3)+','+Math.round(p[1]/3)
 const lanes=CAR.filter(s=>s.l>70)
 const long=D.streets.filter(s=>s.l>40&&['trail','walk','stair','main','local'].includes(s.t))
 const geo=(fn)=>{const b=new Batch();const z=ground(CX,CY);fn(b,z);const g=new T.BufferGeometry();for(let i=0;i<b.v.length;i+=3)b.v[i+1]+=ZB-z;g.setAttribute('position',new T.Float32BufferAttribute(b.v,3));g.setAttribute('color',new T.Float32BufferAttribute(b.c,3));g.computeVertexNormals();return g}
 const add=(g,list,speed,name,off)=>{const mat=new T.MeshStandardMaterial({vertexColors:true,roughness:.8}),m=new T.InstancedMesh(g,mat,list.length);m.frustumCulled=false;group('details').add(m);movers.push({m,lift:name==='walker'?(w,q)=>{const z=w.up?w.up(w.s,surf(...q)):surf(...q);return z}:(w,q)=>surf(...q),list:list.map(s=>({up:s.t==='stair'?s.up||(s.up=climbs(s)):null,p:s.p,l:s.p.reduce((n,q,i)=>i?n+dist(q,s.p[i-1]):0,0),s:rand()*s.l,d:rand()<.5?1:-1,v:speed*(.8+rand()*.4)})),off})}
 const pick=(a,n)=>Array.from({length:a.length?n:0},()=>choice(a))
 for(const k of ['#d7d9d8','#8f2f2a','#31485c'])add(geo((b,z)=>car(b,[CX,CY],z,0,k)),pick(lanes,small?3:6),7,'car',1.5)
 add(geo((b,z)=>{b.box([CX,CY],z+.35,0,6.6,2.1,1.1,'#f4efe2');b.box([CX,CY],z+1.4,0,6.2,2,.9,'#31474e');b.box([CX,CY],z+2.25,0,6.6,2.1,.25,KIT.violet);for(const x of [-2.1,2.1])b.box([CX+x,CY],z,0,.8,2.15,.7,'#1d2224')}),pick(lanes,2),6,'bus',1.5)
 for(let i=0;i<6;i++)add(geo((b,z)=>person(b,[CX,CY],z,0)),pick(long,small?8:20),1.25,'walker',.7)
 moveAll(0)
}
const moveObj={o:null}
function moveAll(dt){
 const o=moveObj.o||(moveObj.o=new T.Object3D())
 for(const g of movers){g.list.forEach((w,i)=>{
  w.s+=w.v*w.d*dt;if(w.s>w.l){w.s=w.l;w.d=-1}if(w.s<0){w.s=0;w.d=1}
  let s=w.s,k=1;while(k<w.p.length-1&&s>dist(w.p[k-1],w.p[k])){s-=dist(w.p[k-1],w.p[k]);k++}
  const a=w.p[k-1],b=w.p[k],l=dist(a,b)||1,ang=Math.atan2((b[1]-a[1])*w.d,(b[0]-a[0])*w.d),q=at(mix(a,b,clamp(s/l,0,1)),ang,0,-g.off),z=g.lift(w,q),f=g.off>1?surf(...at(q,ang,1.5,0)):z
  o.position.copy(W(q[0],q[1],z+(g.off>1?.1:.2)));o.rotation.set(0,ang,g.off>1?Math.atan((f-z)/1.5):0,'YXZ');o.updateMatrix();g.m.setMatrixAt(i,o.matrix)});g.m.instanceMatrix.needsUpdate=true}
}

// plan diagram used by the rules view: volumes coloured by height tier
const TIER={H1:['#2f8f83','1 storey on the crown'],H2:['#e0b02f','2 storeys, slope under 15 %'],H3:['#e0762f','3 storeys, slope 15 to 28 %'],H4:['#a3352c','up to 4 storeys, 2 above the street']}
function tierVolumes(){const B=new Batch();for(const f of D.buildings)B.prism(f.r,Math.min(...f.r.map(p=>ground(...p)))-1,f.top,TIER[f.t][0]);const m=B.flush('tiers');m.material=new T.MeshStandardMaterial({vertexColors:true,side:T.DoubleSide,roughness:.7})}
