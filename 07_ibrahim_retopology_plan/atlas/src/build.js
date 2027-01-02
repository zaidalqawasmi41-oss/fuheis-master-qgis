// Limestone houses, arcades and civic buildings. Carried over from the Hillside Atlas and fitted to the stepped houses of this plan.
const tints=new Map(),tint=c=>{if(!tints.has(c))tints.set(c,new T.Color(c));return tints.get(c)}
let stoneMat,plainMat,glassMat,G_             // G_: every window pane, drawn with a reflecting material
function makeMaterials(){
 const cv=document.createElement('canvas');cv.width=cv.height=256;const g=cv.getContext('2d');g.fillStyle='#e9e3d4';g.fillRect(0,0,256,256)
 const rows=8,rh=32;for(let r=0;r<rows;r++){let x=(r%2)*-30;while(x<256){const bw=46+Math.floor(rand()*28),v=236+Math.floor(rand()*19);g.fillStyle=`rgb(${v},${v-4},${v-12})`;g.fillRect(x+1.2,r*rh+1.2,bw-2.4,rh-2.4);g.fillStyle='rgba(255,253,246,.5)';g.fillRect(x+2,r*rh+2,bw-3.6,2);x+=bw}}
 for(let i=0;i<1500;i++){g.fillStyle=i%2?'rgba(140,128,108,.07)':'rgba(255,255,250,.10)';g.fillRect(rand()*256,rand()*256,2,1.5)}
 const tex=new T.CanvasTexture(cv);tex.colorSpace=T.SRGBColorSpace;tex.wrapS=tex.wrapT=T.RepeatWrapping;tex.anisotropy=Math.min(8,renderer.capabilities.getMaxAnisotropy())
 stoneMat=new T.MeshStandardMaterial({map:tex,vertexColors:true,side:T.DoubleSide,roughness:.9});plainMat=new T.MeshStandardMaterial({vertexColors:true,side:T.DoubleSide,roughness:.82})
 glassMat=new T.MeshStandardMaterial({vertexColors:true,side:T.DoubleSide,roughness:.12,metalness:.55,envMapIntensity:1.5});G_=new Batch();G_.mat=glassMat
}
class Batch{
 constructor(stone=false){this.v=[];this.c=[];this.uv=[];this.stone=stone}
 tri(a,b,c,k,u=[0,0],v=[1,0],w=[0,1]){const h=tint(k);for(const p of [a,b,c]){this.v.push(p[0]-CX,p[2]-ZB,CY-p[1]);this.c.push(h.r,h.g,h.b)}this.uv.push(...u,...v,...w)}
 quad(a,b,c,d,k){const w=Math.hypot(b[0]-a[0],b[1]-a[1])/4.5;let h=Math.abs(d[2]-a[2])/2.8;if(h<.05)h=Math.hypot(d[0]-a[0],d[1]-a[1])/4.5
  this.tri(a,b,c,k,[0,0],[w,0],[w,h]);this.tri(c,d,a,k,[w,h],[0,h],[0,0])}
 cap(rings,z,k){const p=rings.map(r=>r.map(a=>new T.Vector2(a[0],a[1]))),f=rings.flat().map(q=>[q[0],q[1],z]),t=q=>[q[0]/5,q[1]/5]
  for(const [i,j,l] of T.ShapeUtils.triangulateShape(p[0],p.slice(1)))this.tri(f[i],f[j],f[l],k,t(f[i]),t(f[j]),t(f[l]))}
 box(c,z,a,w,d,h,k){const b=[[-w,-d],[w,-d],[w,d],[-w,d]].map(([x,y])=>[...at(c,a,x/2,y/2),z]),t=b.map(q=>[q[0],q[1],z+h]);this.quad(...t,k);for(let i=0;i<4;i++){const j=(i+1)%4;this.quad(b[i],b[j],t[j],t[i],k)}}
 post(c,z,r,h,k,n=6,r2=r){for(let i=0;i<n;i++){const a=i*tau/n,b=(i+1)*tau/n,p=(q,s,y)=>[c[0]+Math.cos(q)*s,c[1]+Math.sin(q)*s,y];this.quad(p(a,r,z),p(b,r,z),p(b,r2,z+h),p(a,r2,z+h),k);this.tri(p(a,r2,z+h),p(b,r2,z+h),[c[0],c[1],z+h],k)}}
 prism(r,z0,z1,k,top=k){eachEdge(r,(a,b)=>this.quad([...a,z0],[...b,z0],[...b,z1],[...a,z1],k));this.cap([r],z1,top)}
 wall(p,t,h,k,cap=k,depth=.9){                     // dry-stone wall draped on the ground
  for(let i=1;i<p.length;i++){const a=p[i-1],b=p[i],l=dist(a,b),n=Math.max(1,Math.ceil(l/5)),s=Math.atan2(b[1]-a[1],b[0]-a[0])
   for(let j=0;j<n;j++){const u=mix(a,b,j/n),v=mix(a,b,(j+1)/n),zu=ground(...u),zv=ground(...v),L=at(u,s,0,t/2),R=at(u,s,0,-t/2),M=at(v,s,0,t/2),N=at(v,s,0,-t/2)
    this.quad([...L,zu-depth],[...M,zv-depth],[...M,zv+h],[...L,zu+h],k);this.quad([...N,zv-depth],[...R,zu-depth],[...R,zu+h],[...N,zv+h],k);this.quad([...L,zu+h],[...M,zv+h],[...N,zv+h],[...R,zu+h],cap)}}}
 wallZ(p,t,h,k,cap=k,depth=.9){                   // the same on given levels
  for(let i=1;i<p.length;i++){const a=p[i-1],b=p[i],s=Math.atan2(b[1]-a[1],b[0]-a[0]),L=at(a,s,0,t/2),R=at(a,s,0,-t/2),M=at(b,s,0,t/2),N=at(b,s,0,-t/2),zu=a[2],zv=b[2],du=zu-ground(a[0],a[1])+depth,dv=zv-ground(b[0],b[1])+depth
   this.quad([...L,zu-du],[...M,zv-dv],[...M,zv+h],[...L,zu+h],k);this.quad([...N,zv-dv],[...R,zu-du],[...R,zu+h],[...N,zv+h],k);this.quad([...L,zu+h],[...M,zv+h],[...N,zv+h],[...R,zu+h],cap)}}
 flush(k,cast=true){if(!this.v.length)return;const g=new T.BufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute(this.v,3));g.setAttribute('color',new T.Float32BufferAttribute(this.c,3));g.setAttribute('uv',new T.Float32BufferAttribute(this.uv,2));g.computeVertexNormals()
  const m=new T.Mesh(g,this.mat||(this.stone?stoneMat:plainMat));m.castShadow=cast;m.receiveShadow=true;group(k).add(m);this.v=[];this.c=[];this.uv=[];return m}
}
// one face of one storey: openings with frame, sill, lintel, keystone, balcony or arch
function openings(S,P,a,ang,l,z,h,o){
 const q=(u,v,y)=>[...at(a,ang,u,-v),z+y],pane=(u,v,y,w,t,c)=>P.quad(q(u-w/2,v,y),q(u+w/2,v,y),q(u+w/2,v,y+t),q(u-w/2,v,y+t),c),glass=(u,v,y,w,t,c)=>(chance(a[0]+u,a[1]+y+z,5)<.34?LIT:G_).quad(q(u-w/2,v,y),q(u+w/2,v,y),q(u+w/2,v,y+t),q(u-w/2,v,y+t),c),trim='#faf7ee'
 if(o.arcade&&l>=6){
  const n=clamp(Math.round(l/3.6),2,9),w=l/n
  for(let i=0;i<n;i++){const u=(i+.5)*w,c=at(a,ang,u,-.5);S.box(at(a,ang,u-w/2+.16,-.45),z,ang,.5,.9,h-.5,o.stone)
   const r=w/2-.38,sp=h-.75-r;for(let k=0;k<8;k++){const t0=pi*k/8,t1=pi*(k+1)/8,f=(t,y)=>[...at(a,ang,u+Math.cos(t)*r,-.9),z+y];S.quad(f(t0,sp+Math.sin(t0)*r),f(t1,sp+Math.sin(t1)*r),f(t1,h-.3),f(t0,h-.3),o.stone)}
   glass(u,.06,.1,w-.7,h-.95,'#33464a');pane(u,.08,h-1.45,w-.7,.09,'#172325')
   if(i%2===0&&o.shop){P.box(at(a,ang,u,-1.55),z+h-1.0,ang,w-.5,1.3,.1,choice(['#b86a43','#7b8f6a','#d9c79c','#a84f3a']));P.box(at(a,ang,u,-.35),z+.05,ang,w-1,.5,.75,'#a07a52')}}
  P.box(at(a,ang,l/2,-.5),z+h-.34,ang,l,1.05,.2,trim);return
 }
 const n=clamp(Math.floor(l/3.3),1,14)
 for(let i=0;i<n;i++){
  const u=(i+.5)*l/n,door=o.door&&i===n>>1,balcony=o.balcony&&l>=8&&(i===0||i===n-1)
  const w=door?1.35:balcony?2.1:o.civic?1.7:1.2,b=door||balcony?.12:.9,t=door?2.35:balcony?2.3:1.6
  pane(u,.06,b-.12,w+.34,t+.3,trim);if(door){pane(u,.10,b,w,t,'#6e4a2c');pane(u,.12,b,.06,t,'#4a3220');doorway(S,P,a,ang,u,z)}else glass(u,.10,b,w,t,'#33454f')
  // iron grilles on the windows by the lane
  if(o.grille&&!door&&!balcony){for(let x=-w/2+.2;x<w/2;x+=.28)P.box(at(a,ang,u+x,-.17),z+b,ang,.028,.028,t,'#2f3638');for(const y of [.35,t-.3])P.box(at(a,ang,u,-.17),z+b+y,ang,w,.03,.03,'#2f3638')}
  if(!door){pane(u,.12,b,.07,t,'#e8e0cf');P.box(at(a,ang,u,-.13),z+b-.15,ang,w+.44,.28,.12,trim)}
  if(o.old&&!door){P.box(at(a,ang,u,-.1),z+b+t+.14,ang,w+.5,.24,.24,trim);P.box(at(a,ang,u,-.13),z+b+t+.10,ang,.28,.28,.36,'#fff')}
  if(o.shutters&&!door&&!balcony)for(const s of [-1,1])pane(u+s*(w/2+.36),.09,b,.46,t,o.shutters)
  if(balcony){P.box(at(a,ang,u,-.62),z-.02,ang,w+.8,1.24,.16,trim);for(let k=0;k<7;k++)P.box(at(a,ang,u+(k/6-.5)*(w+.7),-1.2),z+.14,ang,.05,.05,.86,'#3a4144');P.box(at(a,ang,u,-1.2),z+.98,ang,w+.8,.07,.07,'#3a4144')
   const h=chance(a[0]+u,a[1]+z,9);if(h<.5){pot(P,at(a,ang,u-w/2,-.95),z+.14,.17,h<.18?'#b5336e':null);pot(P,at(a,ang,u+w/2,-.95),z+.14,.14)}}
 }
}
const tileOf=f=>Math.floor(f.c[0]/160)*100+Math.floor(f.c[1]/160)
// water tank on a stand and a tilted solar heater, as on every roof in Jordan
function roofKit(P,q,z,a){for(const x of [-.4,.4])for(const y of [-.4,.4])P.box(at(q,a,x,y),z,a,.07,.07,1,'#8d9391');P.post(q,z+1,.55,1.1,'#f2f4f3',9);P.post(q,z+2.1,.56,.12,'#dfe4e3',9,.2)
 const f=(u,v,h)=>[...at(q,a,1.7+u,v),z+h];P.quad(f(-.8,-.8,.35),f(.8,-.8,.35),f(.8,.55,1.25),f(-.8,.55,1.25),'#1f3a52');P.box(at(q,a,1.7,.75),z+1.2,a,1.7,.42,.42,'#e9edee');for(const u of [-.7,.7])P.box(at(q,a,1.7+u,.6),z,a,.06,.06,1.2,'#8d9391')}
// the box around a house: centre, heading of the side that looks down the slope, width and depth
function frameOf(f){const r=f.r,i=dist(r[0],r[1])>dist(r[1],r[2])?0:1,a=Math.atan2(r[i+1][1]-r[i][1],r[i+1][0]-r[i][0]);let best=null;for(const [h,w,d] of [[a,dist(r[i],r[i+1]),dist(r[(i+1)%4],r[(i+2)%4])],[a+pi,dist(r[i],r[i+1]),dist(r[(i+1)%4],r[(i+2)%4])]]){const z=ground(...at(f.c,h,0,-d/2-2.5));if(!best||z<best.g)best={a:h,w,d,g:z}}return best}
// cabin on posts: timber, a deck and glass to the view, a light roof between the crowns
function cabin(S,P,f){
 const {a,w,d}=frameOf(f),z=f.z+.35,k=choice(['#9a6a3f','#a87548','#8d6140']),q=(u,v)=>at(f.c,a,u,v),H=2.7
 for(const u of [-.42,0,.42])for(const v of [-.5-1.9/d,-.1,.42]){const p=q(u*w,v*d),g=ground(...p);P.post(p,g-.5,.13,z-g+.4,'#6b4a30',6)}
 P.box(q(0,-1.1),z-.1,a,w+.5,d+2.6,.2,'#b5895a');P.box(q(0,0),z+.1,a,w,d,H,k)
 for(let u=-w/2+.25;u<w/2;u+=.5)for(const s of [-1,1])P.box(q(u,s*(d/2+.03)),z+.1,a,.07,.05,H,'#7e5533');for(let v=-d/2+.25;v<d/2;v+=.5)for(const s of [-1,1])P.box(q(s*(w/2+.03),v),z+.1,a,.05,.07,H,'#7e5533')
 const pane=(u0,u1,v,h0,h1)=>{const e=(u,h)=>[...q(u,v),z+h];G_.quad(e(u0,h0),e(u1,h0),e(u1,h1),e(u0,h1),'#2f434c')};pane(-w*.4,w*.16,-d/2-.09,.2,2.4);for(const u of [-.4,-.21,-.02,.16])P.box(q(u*w,-d/2-.1),z+.1,a,.09,.09,2.35,'#f0e6d0');P.box(q(w*.33,-d/2-.07),z+.1,a,.95,.1,2.1,'#5b3a22');P.box(q(w*.33,-d/2-.16),z+2.3,a,.22,.14,.22,'#f7c35a')
 const R=(u,v,h)=>[...q(u*(w/2+.7),v),z+h],lo=d/2+.6,hi=-d/2-2.1;P.quad(R(-1,hi,3.55),R(1,hi,3.55),R(1,lo,2.75),R(-1,lo,2.75),'#5f7355');P.quad(R(-1,hi,3.38),R(1,hi,3.38),R(1,lo,2.58),R(-1,lo,2.58),'#c79a67');P.quad(R(-1,hi,3.38),R(1,hi,3.38),R(1,hi,3.55),R(-1,hi,3.55),'#8a6038');for(const s of [-1,1]){P.quad(R(s,hi,3.38),R(s,lo,2.58),R(s,lo,2.75),R(s,hi,3.55),'#8a6038');P.box(q(s*(w/2+.1),-d/2-2.05),z+.1,a,.14,.14,3.3,'#7c4a26')}
 for(const h of [.55,1]){P.box(q(0,-d/2-2.3),z+h,a,w+.4,.06,.06,'#7c4a26');for(const s of [-1,1])P.box(q(s*(w/2+.2),-d/2-1.2),z+h,a,.06,2.2,.06,'#7c4a26')}
 P.box(q(-w*.2,-d/2-1.3),z+.1,a,1.5,.5,.42,'#a86934');P.box(q(w*.28,-d/2-1.4),z+.1,a,.55,.55,.75,'#c96f45')
}
// house between the olives: a timber veranda to the valley and a planted roof
function veranda(S,P,f,top){
 const {a,w,d}=frameOf(f),z=f.z,q=(u,v)=>at(f.c,a,u,v),v0=-d/2-1.25
 const g=Math.min(ground(...q(-w/2,v0-1.2)),ground(...q(w/2,v0-1.2)));S.box(q(0,v0),g-.6,a,w*.86,2.6,z-g+.5,'#d2c29c');P.box(q(0,v0),z-.12,a,w*.9,2.8,.14,'#b5895a')
 for(let i=0;i<4;i++)P.box(q((i/3-.5)*w*.82,v0-1.15),z,a,.16,.16,2.75,'#7c4a26');P.box(q(0,v0-1.15),z+2.72,a,w*.9,.16,.2,'#7c4a26');for(let i=0;i<=12;i++)P.box(q((i/12-.5)*w*.88,v0),z+2.9,a,.1,2.9,.12,'#a86934')
 P.box(q(0,v0-.1),z+3.02,a,w*.7,2.1,.1,'#6f8f45');P.box(q(-w*.2,v0),z,a,1.5,.8,.72,'#a86934');for(const u of [-.34,.05])P.box(q(u*w,v0),z,a,.45,.45,.45,'#8a5a34')
 P.cap([f.r.map(p=>mix(p,f.c,.05))],top+.3,choice(['#7f9450','#8a9a58','#75894a']));for(let i=0;i<9;i++){const p=mix(f.c,choice(f.r),rand()*.8);P.post(p,top+.3,.25+rand()*.3,.25+rand()*.35,choice(['#93a65c','#6f8a44','#a9a45e','#a58cae']),5,.12)}
}
function architecture(){
 seed=289
 // what is already there: real outlines; the ones near the plan get doors, windows and roof life
 const C=new Batch(true),Q=new Batch();let t0=null
 for(const f of D.context.slice().sort((a,b)=>tileOf(a)-tileOf(b))){
  if(t0!==null&&tileOf(f)!==t0){C.flush('context');Q.flush('context');G_.flush('context')}t0=tileOf(f)
  const g=f.r.map(p=>ground(...p)),n=f.n||choice([2,2,2,3]),lo=Math.min(...g),hi=Math.max(...g),t=Math.max(hi+2.9,lo+n*3.2+.3),stone=choice(['#e9e2d1','#e3d9c3','#eee8da','#dfd4bd','#e6ddd0']),old=rand()<.35,shutters=choice([null,null,null,'#6b7f86','#7c5a3e'])
  C.prism(f.r,lo-1.2,t,stone,'#d5ccb8');const levels=Math.max(1,Math.floor((t-lo-.2)/3.2));let low=0,lm=1e9;f.r.forEach((a,i)=>{const b=f.r[(i+1)%f.r.length],m=ground(...mix(a,b,.5));if(dist(a,b)>4&&m<lm){lm=m;low=i}})
  eachEdge(f.r,(a,b,l,ang,i)=>{C.box(mix(a,b,.5),t-.1,ang,l+.1,.3,.8,stone);Q.box(mix(a,b,.5),t+.68,ang,l+.2,.42,.12,'#f3efe4')
   if(l>2.6)for(let k=0;k<levels;k++){const z=t-(k+1)*3.2;if(z<ground(...at(a,ang,l/2,-1.2))-.5)continue;Q.box(mix(a,b,.5),z-.08,ang,l+.1,.2,.14,'#f0eadb')
    if(f.near)openings(C,Q,a,ang,l,z,3.2,{stone,old,shutters,door:i===low&&z-ground(...at(a,ang,l/2,-1.2))<1.4,balcony:k===0&&levels>1&&l>8&&rand()<.5})
    else{const c=clamp(Math.floor(l/3.6),1,9);for(let q=0;q<c;q++){const u=(q+.5)*l/c,p=(x,y)=>[...at(a,ang,u+x,-.05),z+y];G_.quad(p(-.6,1),p(.6,1),p(.6,2.45),p(-.6,2.45),'#3b4d56')}}}})
  const c=centre(f.r),a0=Math.atan2(f.r[1][1]-f.r[0][1],f.r[1][0]-f.r[0][0]),put=k=>{const q=mix(c,f.r[k%f.r.length],.4);return inside(q,f.r)?q:c}
  if(f.r.length<40){C.box(put(0),t,a0,2.6,2.4,2.3,stone);roofKit(Q,put(2),t,a0);if(rand()<.5)roofKit(Q,put(Math.floor(f.r.length*.7)),t,a0)}
 }
 C.flush('context');Q.flush('context');G_.flush('context')

 const S=new Batch(true),P=new Batch()
 const nearPublic=c=>D.public.some(p=>['square','saha','theatre'].includes(p.k)&&dist(p.c,c)<95)
 // one mesh per 160 m tile, so that only the houses in view are drawn
 const tile=tileOf;let last=null
 for(const f of D.buildings.slice().sort((a,b)=>tile(a)-tile(b))){
  if(last!==null&&tile(f)!==last){S.flush('buildings');P.flush('buildings');G_.flush('buildings')}last=tile(f)
  if(f.u==='forest_cabin'){cabin(S,P,f);continue}
  const grove=f.u==='grove_house',shared=(a,b)=>f.pw?.some(k=>{const p=f.r[k],q=f.r[(k+1)%f.r.length];return nearest(mix(a,b,.5),[p,q])<.7})
  const civic=f.u==='public_facility',shop=f.u==='mixed_use',old=!civic&&rand()<.3
  const stone=civic?'#eadfc5':grove?choice(['#dccca6','#d6c59c','#e0d2b0']):choice(['#f3eee1','#eee5d2','#e8dcc4','#f2e9d6','#e6d9bd']),fh=f.t==='H1'?3.9:3.4,trim='#faf7ee'
  const shutters=civic?null:choice([null,null,'#5f7f78','#7c5a3e','#6c8394']),slab='#d8cfba'
  const low=Math.min(...f.r.map(p=>ground(...p)))-1.2,step=f.r2&&f.a>1,tMain=f.z+(step?f.a-1:f.a)*fh
  const body=(r,z0,z1,first,n,base)=>{
   eachEdge(r,(a,b,l,ang,i)=>{
    S.quad([...a,z0],[...b,z0],[...b,z1],[...a,z1],stone)
    S.box(mix(a,b,.5),z1-.02,ang,l+.1,.3,.86,stone);P.box(mix(a,b,.5),z1+.82,ang,l+.24,.44,.13,trim)
    for(let k=0;k<n;k++){const z=base+k*fh;if(k||first)P.box(mix(a,b,.5),z-.1,ang,l+.14,.2,.18,trim)
     const front=!first&&i===f.f
     if(l>2.6&&!shared(a,b)){
      if(front&&shop&&k===0&&l>3.6)shopfront(S,P,a,ang,l,z,fh,stone)
      else openings(S,P,a,ang,l,z,fh,{stone,civic,old,shutters,door:front&&k===0&&!shop,arcade:k===0&&!first&&civic&&l>12,shop,grille:k===0&&!first&&!civic&&!shop,balcony:(k>=1||first)&&!old&&!civic&&i===f.f})
      // something green up one corner of many fronts
      if(front&&!first&&k===0&&!civic&&!grove){const h=chance(a[0],a[1],13);if(h<(shop?.16:.42))climber(P,a,ang,h*10%1<.5?.45:l-.45,z,Math.min(6.2,n*fh-.3),h*100%1<.55)}}}
   })
   P.cap([r],z1+.02,slab)
  }
  // lower storeys open to the downhill side only, where the ground falls away from the entrance level
  eachEdge(f.r,(a,b,l,ang)=>{const m=at(a,ang,l/2,-1.5),g=ground(...m);if(!shared(a,b))for(let k=1;k<=Math.max(f.b,Math.floor((f.z-g)/fh));k++){const z=f.z-k*fh;if(k<=3&&g<z+1.1&&l>3)openings(S,P,a,ang,l,z,fh,{stone,old:true,shutters,door:k===f.b&&g>z-.8&&l>6});else if(k<=3&&g<z+1.1+fh*.6&&l>3)S.box(at(a,ang,l/2,-.06),z+fh-.2,ang,l,.14,.16,trim)}
   S.box(mix(a,b,.5),f.z-.35,ang,l+.1,.18,.4,'#d6cab0')})
  body(f.r,low,tMain,false,step?f.a-1:f.a,f.z)
  let roof=f.r,top=tMain
  if(step){body(f.r2,tMain,f.top,true,1,tMain);roof=f.r2;top=f.top
   const t=f.r.find(p=>!inside(mix(p,f.c,.15),f.r2));if(t){const q=mix(t,f.c,.28),a=f.z%3;P.post(q,tMain,.28,.5,'#b5683f',7,.36);P.box(q,tMain+.5,a,.8,.8,.6,'#6b8a4e')}}
  // roofs: stair head, tank, solar heater, a pergola on some
  const c=centre(roof),a0=Math.atan2(roof[1][1]-roof[0][1],roof[1][0]-roof[0][0]),put=t=>{const q=mix(c,roof[t%roof.length],.38);return inside(q,roof)?q:c}
  if(grove)veranda(S,P,f,top)
  else if(civic){for(let u=-3;u<=3;u++)for(const v of [-1.3,1.3]){const q=at(c,a0,u*2.6,v*1.4);if(inside(q,roof)&&inside(at(q,a0,1.2,0),roof)&&inside(at(q,a0,-1.2,0),roof))P.box(q,top+.35,a0,2.2,1.5,.08,'#26415c')}}
  else{
   const s=put(0);S.box(s,top,a0,2.5,2.2,2.3,stone);P.box(s,top+2.3,a0,2.8,2.5,.16,trim)
   roofKit(P,put(2),top,a0)
   if(rand()<.38){const v=put(3);if(dist(v,s)>3.4){for(const x of [-1.5,1.5])for(const y of [-1.2,1.2])P.box(at(v,a0,x,y),top,a0,.14,.14,2.2,'#8a6545');for(let i=-3;i<=3;i++)P.box(at(v,a0,i*.52,0),top+2.2,a0,.12,2.9,.1,'#a87c50');P.box(at(v,a0,0,0),top+2.3,a0,2.6,2,.08,'#7a9a5a')}}
  }
 }
 S.flush('buildings');P.flush('buildings');G_.flush('buildings')
 // garden walls on the plot lines
 const G=new Batch(true);for(const p of D.plots)G.wall([...p.r,p.r[0]],.3,.75,'#e0d3b4','#efe6cf',.7);G.flush('walls')
 // squares, courtyards, courts and theatre tiers
 const A=new Batch(true),B=new Batch()
 const TOP={paving:'#e9dcbb',court:'#e6d6b0',sports_court:'#b5654a',playground:'#d9a860',parking:'#9b9a94',stage:'#e9dfc7',tier:'#efe6cf'}
 for(const s of D.slabs){A.cap(s.r,s.z,TOP[s.k]);for(const r of s.r)eachEdge(r,(a,b)=>A.quad([...a,s.z-(s.k==='tier'||s.k==='stage'?1.6:3.2)],[...b,s.z-(s.k==='tier'||s.k==='stage'?1.6:3.2)],[...b,s.z],[...a,s.z],'#d8c9a5'))
  if(s.st){const [x,y,deg,rise]=s.st,a=deg*rad,n=Math.max(3,Math.round(rise/.17));for(let i=0;i<n;i++)A.box(at([x,y],a,-(n-i-.5)*.34,0),s.z-.3,a,.36,4.2,.3+rise*(i+1)/n,i%2?'#f3ead2':'#ede2c6')}
  const r=s.r[0],c=centre(r)
  if(s.k==='sports_court'||s.k==='parking'){const e=[0,1].map(i=>dist(r[i],r[i+1])),L=Math.max(...e),w=Math.min(...e),i=e[0]>e[1]?0:1,a=Math.atan2(r[i+1][1]-r[i][1],r[i+1][0]-r[i][0]),z=s.z+.02
   const ln=(u,v,x,y)=>B.box(at(c,a,u,v),z,a,x,y,.03,'#fbf6ea')
   if(s.k==='parking'){for(let u=-L/2+1.3;u<L/2;u+=2.6)for(const t of [-1,1])ln(u,t*(w/2-2.4),.1,4.4);for(let u=-L/2+2.6;u<L/2-1.5;u+=2.6)for(const t of [-1,1])if(rand()<.6)car(B,at(c,a,u,t*(w/2-2.5)),z,a+pi/2)}
   else{ln(0,w/2-.6,L-1.2,.1);ln(0,-w/2+.6,L-1.2,.1);ln(0,0,.1,w-1.2);for(const t of [-1,1]){ln(t*(L/2-.6),0,.1,w-1.2);B.box(at(c,a,t*(L/2-1),0),z,a,.14,.14,3,'#4b5960');B.box(at(c,a,t*(L/2-1.5),0),z+2.7,a,.1,1.7,1.1,'#f4f4ee')}}}
 }
 A.flush('ground');B.flush('ground')
}
function car(B,p,z,a,k){k=k||choice(['#d7d9d8','#8f2f2a','#31485c','#eeeae0','#55605a','#b9a06a']);B.box(p,z+.35,a,4.1,1.75,.62,k);B.box(at(p,a,-.2,0),z+.97,a,2.2,1.55,.55,'#2b373d');B.box(at(p,a,-.2,0),z+1.5,a,1.9,1.5,.06,k);for(const x of [-1.3,1.3])B.box(at(p,a,x,0),z,a,.62,1.8,.6,'#1d2224')}
