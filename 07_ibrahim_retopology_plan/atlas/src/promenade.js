// The valley side of the main street: a promenade on slender columns with a parapet or railing, benches,
// trees in square stone pits and warm lamps, after the plan's street renders.
const treeLift=new Map()                       // trees that stand on a deck or a planter, not on the ground
function pitTree(kind,p,z,h){const x=Math.round(p[0]*10)/10,y=Math.round(p[1]*10)/10;(D.trees[kind]||(D.trees[kind]=[])).push(x,y,h);treeLift.set(x+','+y,z)}
function streetLamp(B,p,z,a){               // dark pole, short arm over the walk, a warm head
 B.post(p,z,.09,.35,'#30373a',8,.07);B.post(p,z+.3,.055,3.9,'#30373a',8,.04)
 const q=at(p,a,0,.55);B.box(at(p,a,0,.28),z+4.12,a,.07,.62,.07,'#30373a');B.box(q,z+4.05,a,.34,.34,.07,'#30373a');LAMP.box(q,z+3.8,a,.24,.24,.24,'#ffd58a');glows.push([q[0],q[1],z+3.9,3.2])
}
function bench(S,B,p,z,a){                   // stone ends, timber seat and back
 for(const u of [-.85,.85])S.box(at(p,a,u,0),z,a,.28,.6,.46,'#e3d8bd')
 for(const v of [-.16,0,.16])B.box(at(p,a,0,v),z+.46,a,1.75,.13,.06,'#a56f3c')
 for(const h of [.66,.84])B.box(at(p,a,0,.29),z+h,a,1.75,.05,.12,'#a56f3c');for(const u of [-.8,.8])B.box(at(p,a,u,.3),z+.4,a,.07,.07,.6,'#3a4144')
}
function promenade(){
 const S=new Batch(true),B=new Batch()
 let n=0
 for(const run of D.prom){
  const P=run.map(([ix,iy,ox,oy,z,g])=>({i:[ix,iy],o:[ox,oy],z:z+.2,g}))
  const pt=(q,t)=>mix(q.i,q.o,t),out=q=>{const d=dist(q.i,q.o)||1;return [(q.o[0]-q.i[0])/d,(q.o[1]-q.i[1])/d]}
  for(let k=1;k<P.length;k++){
   const a=P[k-1],b=P[k],an=Math.atan2(b.o[1]-a.o[1],b.o[0]-a.o[0]),top=(q,t,h=0)=>[...pt(q,t),q.z+h]
   // paving in two tones, a stone fascia under it, and the soffit
   for(const [t0,t1,c] of [[0,.86,'#e8ddc4'],[.86,1,'#d3c5a4']])S.quad(top(a,t0),top(a,t1),top(b,t1),top(b,t0),c)
   S.quad(top(a,1,-.5),top(b,1,-.5),top(b,1),top(a,1),'#d9cba8');S.quad(top(a,1,-.64),top(b,1,-.64),top(b,1,-.5),top(a,1,-.5),'#f0e6cd')
   B.quad(top(a,.1,-.46),top(b,.1,-.46),top(b,1,-.46),top(a,1,-.46),'#b9ab8a')
   const drop=(a.z-a.g+b.z-b.g)/2
   if(drop<1.5){                           // low stone parapet where the fall is small
    S.quad(top(a,.93),top(b,.93),top(b,.93,.62),top(a,.93,.62),'#dfd2b2');S.quad(top(a,1),top(b,1),top(b,1,.62),top(a,1,.62),'#d6c8a6');S.quad(top(a,.9,.62),top(b,.9,.62),top(b,1.03,.62),top(a,1.03,.62),'#f4ecd8')
   }else{                                  // steel railing, so that the view stays open
    for(const t of [0,.5]){const p=mix(pt(a,.96),pt(b,.96),t);B.box(p,lerp(a.z,b.z,t),an,.05,.05,1.05,'#343b3e')}
    for(const [h,w] of [[1.05,.07],[.72,.025],[.46,.025],[.2,.025]])beam(B,[...pt(a,.96),a.z+h],[...pt(b,.96),b.z+h],w,w<.05?.025:.06,h>1?'#8a6a48':'#343b3e')
   }
  }
  // columns: slender, with a spreading head, one every six metres where there is room below
  for(let k=1;k<P.length;k+=3){const q=P[k],c=pt(q,.86),g=ground(...c);if(q.z-g<1.3)continue
   S.post(c,g-.8,.42,.95,'#cfc2a0',10,.34);S.post(c,g+.1,.24,q.z-.95-g-.1,'#e6dcc2',10,.2);S.post(c,q.z-.95,.2,.4,'#efe6cf',10,.55)
   const a=P[Math.max(0,k-1)],an=Math.atan2(q.o[1]-a.o[1]-(q.i[1]-a.i[1]),q.o[0]-a.o[0]);beam(S,[...pt(q,0),q.z-.62],[...pt(q,.95),q.z-.62],.35,.18,'#e9dec4')}
  // along the edge in turn: a tree in a stone pit, a bench looking out, a lamp
  for(let k=2;k<P.length-1;k+=3,n++){
   const q=P[k],o=out(q),a=Math.atan2(o[1],o[0])-pi/2,face=Math.atan2(-o[0],o[1])
   if(n%3===0){const c=pt(q,.5);for(const [u,v,w,d] of [[0,-.72,1.6,.16],[0,.72,1.6,.16],[-.72,0,.16,1.28],[.72,0,.16,1.28]])S.box(at(c,a,u,v),q.z,a,w,d,.14,'#b9ab8a');B.box(c,q.z,a,1.28,1.28,.05,'#6f5a40')
    pitTree(n%2?'olive':'pine',c,q.z,n%2?4.2:5.2);for(let i=0;i<14;i++){const p=at(c,rand()*tau,rand()*.55,0);B.post(p,q.z+.04,.09,.18+rand()*.18,choice(['#7f9c48','#93a656','#8a7bb0','#a9a45e']),5,.04)}}
   else if(n%3===1){const c=pt(q,.62);bench(S,B,c,q.z,face+pi);if(rand()<.65)person(B,at(c,face+pi,-.35,-.05),q.z-.35,face,null)}
   else streetLamp(B,pt(q,.9),q.z,Math.atan2(-o[0],o[1])+pi)
   if(rand()<.3)person(B,pt(P[k+1],.25+rand()*.3),P[k+1].z,0)
  }
 }
 S.flush('ground');B.flush('ground')
}
