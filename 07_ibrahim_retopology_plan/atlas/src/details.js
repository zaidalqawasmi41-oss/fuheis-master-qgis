// Shop fronts with Arabic signs, doorways, climbing plants, arched passages, olive planters and the
// evening lights, after the plan's street renders.
let LAMP,LIT,lampMat,litMat,signMat
const glows=[],signs={v:[],uv:[]}
const SHOPS=[['مخبز الفحيص','#6d3b22','bread'],['قهوة','#33463d','cafe'],['حلويات','#7a2f3b','cafe'],['زيت وزيتون','#4d5c2b','jars'],['فخار','#8a4a2c','jars'],['خضار وفواكه','#2f5a3a','fruit'],
 ['أعشاب','#55603a','jars'],['مكتبة','#2d4560','books'],['صيدلية','#1f5c58','none'],['مطعم البيت','#5a3126','cafe'],['ألبان وأجبان','#3d5573','jars'],['تطريز','#5b3566','none']]
function detailMaterials(){
 lampMat=new T.MeshStandardMaterial({vertexColors:true,roughness:.5,side:T.DoubleSide,emissive:'#ffb34d',emissiveIntensity:0});LAMP=new Batch();LAMP.mat=lampMat
 litMat=new T.MeshStandardMaterial({vertexColors:true,side:T.DoubleSide,roughness:.14,metalness:.4,envMapIntensity:1.4,emissive:'#f29a3e',emissiveIntensity:0});LIT=new Batch();LIT.mat=litMat
 const c=document.createElement('canvas');c.width=1024;c.height=768;const g=c.getContext('2d')
 SHOPS.forEach(([t,k],i)=>{const x=i%2*512,y=(i>>1)*128;g.fillStyle=k;g.fillRect(x,y,512,128);g.strokeStyle='#e9d9b0';g.lineWidth=5;g.strokeRect(x+9,y+9,494,110)
  g.fillStyle='#fbf0d2';g.font='700 66px "Segoe UI",Tahoma,Arial';g.textAlign='center';g.textBaseline='middle';g.direction='rtl';g.fillText(t,x+256,y+66,450)})
 const tx=new T.CanvasTexture(c);tx.colorSpace=T.SRGBColorSpace;tx.anisotropy=8
 signMat=new T.MeshStandardMaterial({map:tx,roughness:.6,side:T.DoubleSide,emissive:'#ffffff',emissiveMap:tx,emissiveIntensity:0})
}
function signQuad(A,B,z0,z1,i){             // A to B runs to the right of someone facing the shop
 const u0=i%2*.5,v1=1-(i>>1)/6,v0=v1-1/6,q=[[A,z0,u0,v0],[B,z0,u0+.5,v0],[B,z1,u0+.5,v1],[A,z1,u0,v1]]
 for(const j of [0,1,2,0,2,3]){const [p,z,u,v]=q[j];signs.v.push(p[0]-CX,z-ZB,CY-p[1]);signs.uv.push(u,v)}
}
const chance=(x,y,k)=>((Math.imul((x*131+k)|0,2654435761)^Math.imul((y*137)|0,1597334677))>>>0)%1000/1000
const inHouse=p=>(bins.get(Math.floor(p[0]/BIN)+','+Math.floor(p[1]/BIN))||[]).find(b=>inside(p,b.r))
function pot(P,p,z,r=.24,plant){const k=choice(['#b5653e','#c27a4a','#a9573a']);P.post(p,z,r*.7,r*1.5,k,7,r);P.post(p,z+r*1.4,r*1.25,r*1.3,plant||choice(['#6f8f44','#83a052','#5c7e3a','#a5577f']),6,r*.35)}
function shopfront(S,P,a,ang,l,z,fh,stone){
 const n=clamp(Math.round(l/4.3),1,4),w=l/n,q=(u,v,h)=>[...at(a,ang,u,-v),z+h],g=(u,v)=>ground(...at(a,ang,u,-v))
 const quad=(B,u0,u1,v,h0,h1,k)=>B.quad(q(u0,v,h0),q(u1,v,h0),q(u1,v,h1),q(u0,v,h1),k),wood='#6e4a2c'
 for(let i=0;i<n;i++){
  const u0=i*w+.28,u1=(i+1)*w-.28,m=(u0+u1)/2,width=u1-u0,h=chance(a[0]+i,a[1],7),s=Math.floor(h*SHOPS.length)%SHOPS.length,[,tone,goods]=SHOPS[s]
  // timber frame round a tall window and a door
  quad(LIT,u0,u1,.07,.42,2.55,'#46555a');quad(P,u0,u1,.09,0,.42,'#c9b78f')
  const door=h*7%1<.5?u0+width*.22:u1-width*.22;quad(P,door-.55,door+.55,.11,0,2.4,wood);quad(LIT,door-.36,door+.36,.13,1.05,2.2,'#55666a')
  for(const u of [u0,u1,door-.58,door+.58])P.box(at(a,ang,u,-.13),z,ang,.13,.14,2.62,wood)
  for(let u=u0+1.05;u<u1-.5;u+=1.05)if(Math.abs(u-door)>.75)P.box(at(a,ang,u,-.11),z+.42,ang,.06,.08,2.13,wood)
  P.box(at(a,ang,m,-.14),z+2.5,ang,width+.16,.18,.16,wood);quad(P,u0,u1,.1,2.05,2.1,wood)
  // the sign
  const sw=Math.min(width-.15,2.9)/2;P.box(at(a,ang,m,-.09),z+2.78,ang,sw*2+.16,.1,.62,'#4b3523');signQuad(at(a,ang,m-sw,-.16),at(a,ang,m+sw,-.16),z+2.82,z+3.36,s)
  // timber canopy on brackets, or a striped awning
  const cover=h*13%1
  if(cover<.4){P.quad(q(u0-.1,.08,2.78),q(u1+.1,.08,2.78),q(u1+.1,1.35,2.5),q(u0-.1,1.35,2.5),'#a4683a');P.quad(q(u0-.1,1.35,2.5),q(u1+.1,1.35,2.5),q(u1+.1,1.35,2.38),q(u0-.1,1.35,2.38),wood)
   for(const u of [u0+.05,u1-.05]){beam(P,[...at(a,ang,u,-.1),z+1.95],[...at(a,ang,u,-1.15),z+2.4],.09,.1,wood);beam(P,[...at(a,ang,u,-.08),z+2.62],[...at(a,ang,u,-1.3),z+2.4],.09,.09,wood)}
   for(let u=u0;u<=u1;u+=.55)beam(P,[...at(a,ang,u,-.1),z+2.68],[...at(a,ang,u,-1.33),z+2.41],.06,.05,'#85542f')}
  else if(cover<.8){const k=choice(['#b5573a','#7f9166','#c98a3c','#8a4a62','#4d6f86']),ns=Math.max(4,Math.round(width/.5))
   for(let j=0;j<ns;j++){const x=u0+j*width/ns,y=x+width/ns,c=j%2?'#f1e6cc':k;P.quad(q(x,.1,2.72),q(y,.1,2.72),q(y,1.4,2.22),q(x,1.4,2.22),c);quad(P,x,y,1.4,2.02,2.22,c)}}
  // lantern by the door
  const lu=door>m?u1+.12:u0-.12;P.box(at(a,ang,lu,-.2),z+2.38,ang,.05,.3,.04,'#30373a');LAMP.box(at(a,ang,lu,-.32),z+2.08,ang,.17,.17,.28,'#ffd58a');glows.push([...at(a,ang,lu,-.34),z+2.22,2.4])
  glows.push([...at(a,ang,m,-.5),z+1.5,4.6])
  // what stands outside
  const free=(u,v)=>{const p=at(a,ang,u,-v);return !onCar(p,.5)&&!inHouse(p)&&Math.abs(g(u,v)-z)<.9}
  pot(P,at(a,ang,door-.86,-.42),z);pot(P,at(a,ang,door+.86,-.42),z,.2)
  const other=door>m?u0+width*.3:u1-width*.3
  if(goods==='cafe'&&free(other,1.75)){const c=at(a,ang,other,-1.75),zc=g(other,1.75);P.post(c,zc,.05,.72,'#30373a',6);P.post(c,zc+.72,.42,.05,'#a56f3c',10)
   for(const t of [-1,1]){const p=at(c,ang,t*.72,0);P.box(p,zc+.42,ang,.4,.4,.06,'#6e4a2c');P.box(at(p,ang,t*.19,0),zc+.45,ang,.05,.4,.5,'#6e4a2c');for(const x of [-.15,.15])for(const y of [-.15,.15])P.box(at(p,ang,x,y),zc,ang,.045,.045,.43,'#30373a');if(chance(p[0],p[1],3)<.7)person(P,p,zc-.35,ang)}}
  else if(goods!=='none'&&goods!=='cafe'&&free(other,.8))for(let j=0;j<3;j++){const c=at(a,ang,other+(j-1)*.55,-.62),zc=g(other,.62)
   if(goods==='jars'){pot(P,c,zc,.2,'#b5653e')}else{P.box(c,zc,ang,.5,.42,.32,'#9a7048');const k=goods==='fruit'?choice(['#d9622c','#b8342c','#d9b03c','#6f8f3c']):goods==='bread'?'#d9a45a':choice(['#7a2f3b','#2d4560','#55603a']);for(let t=0;t<5;t++)P.post(at(c,rand()*tau,rand()*.15,0),zc+.3,.1,.12,k,6,.04)}}
  // paved forecourt up to the pavement
  const p0=q(i*w,0,0),p1=q((i+1)*w,0,0),o0=at(a,ang,i*w,-2.2),o1=at(a,ang,(i+1)*w,-2.2);if(!onCar(o0,.2)&&!onCar(o1,.2))P.quad([p0[0],p0[1],ground(...p0)+.09],[...o0,ground(...o0)+.09],[...o1,ground(...o1)+.09],[p1[0],p1[1],ground(...p1)+.09],'#e2d6ba')
 }
 S.box(at(a,ang,l/2,-.12),z+3.38,ang,l+.1,.3,.14,stone)
}
// a front door: stone step, arched head, pots
function doorway(S,P,a,ang,u,z){
 S.box(at(a,ang,u,-.5),z-.5,ang,2,.85,.52,'#d8cba8');S.box(at(a,ang,u,-1.05),z-.6,ang,2.3,.35,.44,'#cfc09a')
 const q=(t,r,v)=>[...at(a,ang,u+Math.cos(t)*r,-v),z+2.45+Math.sin(t)*r]
 for(let i=0;i<8;i++){const t0=pi*i/8,t1=pi*(i+1)/8;P.tri([...at(a,ang,u,-.13),z+2.45],q(t0,.68,.13),q(t1,.68,.13),i%2?'#6e4a2c':'#7c5434');S.quad(q(t0,.68,.16),q(t1,.68,.16),q(t1,.95,.16),q(t0,.95,.16),i%2?'#f5eedc':'#e4d6b4')}
 const h=chance(a[0],a[1],11);if(h<.8)pot(P,at(a,ang,u-1.05,-.35),z,.22);if(h>.3)pot(P,at(a,ang,u+1.05,-.35),z,.27)
 if(h<.35){P.box(at(a,ang,u+1.0,-.12),z+2.1,ang,.05,.2,.04,'#30373a');LAMP.box(at(a,ang,u+1.0,-.24),z+1.86,ang,.14,.14,.24,'#ffd58a');glows.push([...at(a,ang,u+1.0,-.26),z+1.98,2])}
}
// bougainvillea or a vine climbing a corner
function climber(P,a,ang,u,z,h,flower){
 P.box(at(a,ang,u,-.1),z,ang,.09,.09,h*.75,'#6b5138')
 const greens=['#5c7e3a','#6f8f44','#4f7038'],pinks=['#b5336e','#c9487f','#a02d6a','#d2618f']
 for(let i=0;i<Math.round(h*17);i++){const t=Math.pow(rand(),.75),spread=.25+t*t*1.5,x=u+(rand()-.5)*spread*2,y=.2+t*h,v=.1+rand()*.22,s=.13+rand()*.15,k=choice(flower&&t>.35&&rand()<.75?pinks:greens)
  const p=(dx,dv,dy)=>[...at(a,ang,x+dx,-(v+dv)),z+y+dy];P.tri(p(-s,0,0),p(s,rand()*.15,-s*.4),p(0,rand()*.15,s),k);P.tri(p(-s*.6,.05,s*.7),p(0,0,-s),p(s*.8,.08,s*.4),k)}
}
// sabat: a room carried over a lane on an arch, where houses stand close on both sides
function sabats(){
 const S=new Batch(true),P=new Batch(),done=[]
 for(const s of D.streets){
  if(s.t!=='walk'&&s.t!=='stair')continue
  const plan=designed(s);let d=0
  for(let i=1;i<s.p.length;i++){const A=s.p[i-1],B=s.p[i],len=dist(A,B),ang=Math.atan2(B[1]-A[1],B[0]-A[0]);d+=len
   const c=mix(A,B,.5);if(done.length>=18||onCar(c,3)||done.some(q=>dist(q,c)<34))continue
   const cast=t=>{for(let v=1;v<=5.6;v+=.25){const b=inHouse(at(c,ang,0,t*v));if(b&&!b.old)return {v,b}}return null}
   const L=cast(1),R=cast(-1);if(!L||!R||L.b===R.b||L.v+R.v>9.5)continue
   const z=plan?plan(d-len/2):surf(...c),top=Math.min(L.b.top,R.b.top);if(top-z<5.7||Math.abs(z-ground(...c))>1.5)continue
   done.push(c)
   const v0=-R.v-.05,v1=L.v+.05,mid=(v0+v1)/2,hw=Math.min(1.35,(v1-v0)/2-.3),spring=2.35,H=Math.min(6,top-z),D2=1.8,f=(u,v,h)=>[...at(c,ang,u,v),z+h],stone='#e9dfc6',pt=k=>{const t=pi*k/10;return [mid-Math.cos(t)*hw,spring+Math.sin(t)*hw*.85]}
   for(const u of [-D2,D2]){
    for(const [x,y] of [[v0,mid-hw],[mid+hw,v1]])S.quad(f(u,x,-.6),f(u,y,-.6),f(u,y,H),f(u,x,H),stone)
    for(let k=0;k<10;k++){const a=pt(k),b=pt(k+1),o=u*1.02;S.quad(f(u,a[0],a[1]),f(u,b[0],b[1]),f(u,b[0],H),f(u,a[0],H),stone)
     const e=q=>[mid+(q[0]-mid)*(1+.28/hw),spring+(q[1]-spring)*(1+.28/hw)];S.quad(f(o,a[0],a[1]),f(o,b[0],b[1]),f(o,...e(b)),f(o,...e(a)),k%2?'#f6efdd':'#dccca4')}
    const w=u*1.025;LIT.quad(f(w,mid-.55,4.05),f(w,mid+.55,4.05),f(w,mid+.55,5.25),f(w,mid-.55,5.25),'#33454f');P.box(at(c,ang,w,mid),z+3.9,ang,.16,1.4,.12,'#faf7ee');P.box(at(c,ang,w,mid),z+5.28,ang,.16,1.4,.14,'#faf7ee')
   }
   for(let k=0;k<10;k++){const a=pt(k),b=pt(k+1);S.quad(f(-D2,a[0],a[1]),f(D2,a[0],a[1]),f(D2,b[0],b[1]),f(-D2,b[0],b[1]),'#c9b78f')}
   for(const y of [mid-hw,mid+hw])S.quad(f(-D2,y,-.6),f(D2,y,-.6),f(D2,y,spring),f(-D2,y,spring),'#d5c49c')
   S.cap([[f(-D2,v0,0),f(D2,v0,0),f(D2,v1,0),f(-D2,v1,0)].map(q=>[q[0],q[1]])],z+H,'#d8cfba');S.box(at(c,ang,0,mid),z+H,ang,D2*2+.2,v1-v0+.1,.22,'#f3ead2')
   LAMP.box(at(c,ang,0,mid),z+2.9,ang,.2,.2,.24,'#ffd58a');glows.push([...at(c,ang,0,mid),z+3,3])
   climber(P,at(c,ang,-D2,mid-hw-.5),ang-pi/2,0,z,3.6,done.length%2===0)
  }
 }
 S.flush('buildings');P.flush('buildings');console.log('sabats',JSON.stringify(done.map(p=>p.map(Math.round))))
}
// an old olive in a raised stone ring with a seat wall round it
function planter(S,B,c,z,r){
 const n=16,p=(i,q,h)=>[...at(c,i*tau/n,q,0),z+h]
 for(let i=0;i<n;i++){S.quad(p(i,r,-.5),p(i+1,r,-.5),p(i+1,r,.46),p(i,r,.46),i%2?'#ddcfab':'#d3c39c');S.quad(p(i,r+.08,.46),p(i+1,r+.08,.46),p(i+1,r-.45,.46),p(i,r-.45,.46),'#f2ead3');S.quad(p(i,r-.45,.2),p(i+1,r-.45,.2),p(i+1,r-.45,.46),p(i,r-.45,.46),'#d8caa4')}
 B.post(c,z,r-.45,.36,'#735c40',n);pitTree('olive',c,z+.3,2.2+r*1.15)
 for(let i=0;i<Math.round(r*8);i++){const q=at(c,rand()*tau,.3+rand()*(r-.9),0);B.post(q,z+.34,.14,.2+rand()*.25,choice(['#7f9c48','#93a656','#8a7bb0','#b7657a']),5,.05)}
 for(let i=0;i<3;i++)if(rand()<.6){const t=rand()*tau;person(B,at(c,t,r-.18,0),z+.02,t)}
}
function planters(){
 const S=new Batch(true),B=new Batch(),done=[]
 const clear=(c,r)=>!onCar(c,r+1)&&[0,1,2,3,4,5,6,7].every(i=>!inHouse(at(c,i*pi/4,r+.6,0)))
 for(const k of D.courts){const s=D.slabs.find(s=>s.k==='court'&&inside(k.c,s.r[0])),r=Math.min(2.6,Math.max(1.4,Math.sqrt(k.m)/9));if(clear(k.c,r-.6)){planter(S,B,k.c,s?s.z:surf(...k.c),r);done.push(k.c)}}
 // small ones where lanes meet between the houses
 const meet=new Map();for(const s of D.streets)if(s.z&&(s.t==='walk'||s.t==='stair'||s.t==='steps'))for(const i of [0,s.p.length-1]){const key=Math.round(s.p[i][0]/2)+','+Math.round(s.p[i][1]/2);if(!meet.has(key))meet.set(key,{p:s.p[i],z:s.z[i],n:0});meet.get(key).n++}
 for(const m of meet.values()){if(done.length>26||m.n<3||!inHara(m.p,30)||done.some(q=>dist(q,m.p)<45))continue
  for(let t=0;t<8;t++){const c=at(m.p,t*pi/4+.4,3.6,0);if(clear(c,1.4)&&Math.abs(ground(...c)-m.z)<.8){planter(S,B,c,ground(...c),1.4);done.push(c);break}}}
 S.flush('ground');B.flush('ground');console.log('planters',done.length)
}
// warm halos round lamps and shop windows, shown at dusk
let glowPoints=null
function lights(){
 LAMP.flush('details',false);LIT.flush('buildings',false)
 const g=new T.BufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute(signs.v,3));g.setAttribute('uv',new T.Float32BufferAttribute(signs.uv,2));g.computeVertexNormals();const m=new T.Mesh(g,signMat);group('buildings').add(m)
 const c=document.createElement('canvas');c.width=c.height=64;const q=c.getContext('2d'),r=q.createRadialGradient(32,32,0,32,32,32);r.addColorStop(0,'rgba(255,214,140,.95)');r.addColorStop(.25,'rgba(255,170,80,.38)');r.addColorStop(1,'rgba(255,150,60,0)');q.fillStyle=r;q.fillRect(0,0,64,64)
 const tx=new T.CanvasTexture(c),pos=[],size=[];for(const [x,y,z,s] of glows){pos.push(x-CX,z-ZB,CY-y);size.push(s)}
 const p=new T.BufferGeometry();p.setAttribute('position',new T.Float32BufferAttribute(pos,3));p.setAttribute('size',new T.Float32BufferAttribute(size,1))
 glowPoints=new T.Points(p,new T.ShaderMaterial({transparent:true,depthWrite:false,blending:T.AdditiveBlending,uniforms:{map:{value:tx},scale:{value:600}},
  vertexShader:'attribute float size;uniform float scale;void main(){vec4 m=modelViewMatrix*vec4(position,1.);gl_Position=projectionMatrix*m;gl_PointSize=clamp(size*scale/-m.z,0.,180.);}',
  fragmentShader:'uniform sampler2D map;void main(){gl_FragColor=texture2D(map,gl_PointCoord)*vec4(1.,1.,1.,.75);}'}));glowPoints.visible=false;glowPoints.frustumCulled=false;group('details').add(glowPoints)
}
