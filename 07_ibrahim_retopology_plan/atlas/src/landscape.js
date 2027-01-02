// Trees, dry-stone walls, vines, water. Tree forms follow the species kit of the Zone 03 page.
const SPECIES={                         // form, crown width as a share of height, colours
 olive_kept:['olive',1.02,['#7f9166','#8a9b70','#75875d','#93a27b']],olive:['olive',1.0,['#8a9c6b','#96a678','#7f9160']],
 wadi_tree:['oak',.95,['#4f7547','#5b8150','#456a40']],willow:['oak',1.0,['#7fa06a','#8cab74','#739660']],
 oak:['oak',1.1,['#4d7340','#577d48','#446839','#628650']],pistachio:['oak',1.05,['#6b8446','#7a8f4e','#8d8a48']],carob:['oak',1.15,['#45693a','#4f7442']],
 pine:['pine',.72,['#33603f','#3c6a47','#2c5638']],plane:['oak',1.05,['#6f9a4c','#7ba656','#659045']],street_tree:['oak',.72,['#6c9349','#789f52','#5f873f']],
 almond:['oak',1.05,['#e3bdb9','#ecd3c8','#d9a9ae','#a9b476']],fig:['oak',1.1,['#66893f','#719447']],pomegranate:['oak',.95,['#9a8f3a','#b8862f','#7a8f45','#b4623a']],
 scrub:['oak',1.35,['#7c8457','#8b8d60','#6c7a4e','#949065']],cypress:['cypress',.24,['#2f5a3c','#36633f','#2a5036']],
 lemon:['oak',.9,['#5d8a3c','#6a9644']],mulberry:['oak',1.1,['#5f8a40','#6c964a']]}

const pick_=(r,a)=>a[Math.floor(r()*a.length)]
function rng(k){let s=k;return()=>{s=s+0x6D2B79F5|0;let t=Math.imul(s^s>>>15,1|s);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296}}
function leafTexture(narrow){                // a spray of leaves on transparent ground
 const c=document.createElement('canvas');c.width=c.height=256;const g=c.getContext('2d'),r=rng(narrow?7:3)
 for(let i=0;i<(narrow?900:620);i++){const a=r()*tau,d=Math.pow(r(),.62)*112,x=128+Math.cos(a)*d,y=128+Math.sin(a)*d,v=150+105*r()*(1-.25*d/112)|0
  g.fillStyle='rgb('+v+','+v+','+(v*.92|0)+')';g.beginPath();g.ellipse(x,y,narrow?10+r()*7:8+r()*7,narrow?2.2+r()*1.3:4.2+r()*3,r()*pi,0,tau);g.fill()}
 // colour bleeds into the clear texels so that distant leaves keep no dark rim
 const im=g.getImageData(0,0,256,256);for(let i=0;i<im.data.length;i+=4)if(im.data[i+3]<8)im.data[i]=im.data[i+1]=im.data[i+2]=185,im.data[i+3]=0;const f=document.createElement('canvas');f.width=f.height=256;f.getContext('2d').putImageData(im,0,0)
 const t=new T.CanvasTexture(f);t.colorSpace=T.SRGBColorSpace;t.anisotropy=4;return t
}
// unit trees, 1 m tall with a crown 1 m wide
const LOBES={olive:[[0,.68,0,.40,.25],[.22,.60,.12,.28,.19],[-.22,.62,-.14,.29,.20],[.05,.80,-.06,.28,.17],[-.08,.58,.22,.26,.17]],
 oak:[[0,.62,0,.44,.33],[.20,.56,.18,.29,.25],[-.22,.60,-.12,.30,.25],[.03,.82,-.05,.30,.19],[.10,.52,-.24,.26,.2]],
 pine:[[0,.42,0,.47,.10],[.05,.57,.03,.38,.10],[-.03,.71,-.02,.29,.10],[.02,.84,0,.19,.09],[0,.95,0,.09,.07]],
 cypress:[[0,.28,0,.46,.24],[0,.52,0,.42,.26],[0,.74,0,.31,.20],[0,.9,0,.17,.11]]}
function crown(form){
 const pos=[],nor=[],uv=[],col=[],r=rng(form.length*91)
 const n=form==='cypress'?13:form==='pine'?12:13,size=form==='cypress'?.52:form==='pine'?.36:.40
 for(const [x,y,z,R,H] of LOBES[form])for(let i=0;i<n;i++){
  const t=i*2.39996+r()*.6,v=1-2*(i+.5)/n,h=Math.sqrt(1-v*v),d=new T.Vector3(Math.cos(t)*h,v*.9+.1,Math.sin(t)*h).normalize(),k=.72+r()*.2,c=new T.Vector3(x+d.x*R*k,y+d.y*H*k,z+d.z*R*k)
  const w=size*(.8+r()*.45)*(form==='pine'?clamp(R/.38,.45,1.1):form==='cypress'?clamp(R/.4,.5,1):1),hh=form==='cypress'?w*.55:form==='pine'?w*.55:w*.72
  const face=d.clone().add(new T.Vector3((r()-.5)*1.1,(r()-.5)*.9+.25,(r()-.5)*1.1)).normalize(),u=new T.Vector3().crossVectors(new T.Vector3(0,1,.01),face).normalize(),q=new T.Vector3().crossVectors(face,u),s=r()<.5?1:-1
  const V=[[-1,-1],[1,-1],[1,1],[-1,1]].map(([a,b])=>c.clone().addScaledVector(u,a*w/2).addScaledVector(q,b*hh/2))
  for(const j of [0,1,2,0,2,3]){const e=V[j],m=e.clone().sub(new T.Vector3(x*.5,y-.12,z*.5)).normalize().lerp(new T.Vector3(0,1,0),.25).normalize();pos.push(e.x,e.y,e.z);nor.push(m.x,m.y,m.z);uv.push((j===1||j===2)===(s>0)?1:0,j>1?1:0);const f=clamp(.62+.5*(e.y-.4)/.5+d.y*.14,.5,1.16);col.push(f,f,f)}
 }
 return geometry(pos,nor,uv,col)
}
function geometry(pos,nor,uv,col){const g=new T.BufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute(pos,3));if(nor)g.setAttribute('normal',new T.Float32BufferAttribute(nor,3));if(uv)g.setAttribute('uv',new T.Float32BufferAttribute(uv,2));if(col)g.setAttribute('color',new T.Float32BufferAttribute(col,3));return g}
function mass(form,core){                    // solid inside of a crown, and the whole crown from far away
 const pos=[],nor=[],col=[],v=new T.Vector3(),m=new T.Vector3()
 const parts=core?LOBES[form].slice(0,form==='pine'||form==='cypress'?4:3):form==='pine'||form==='cypress'?LOBES[form].slice(0,4):LOBES[form].slice(0,4).map(([x,y,z,R,H])=>[x,y,z,R*1.04,H*1.06])
 for(const [x,y,z,R,H] of parts){const g=new T.IcosahedronGeometry(1,core||parts.length>1?0:1),p=g.attributes.position,k=core?.66:1
  for(let i=0;i<p.count;i++){v.fromBufferAttribute(p,i);const w=1+(core?0:.17*Math.sin(v.x*7.1+1)*Math.sin(v.y*6.3+2)*Math.sin(v.z*6.9));pos.push(x+v.x*R*k*w,y+v.y*H*k*w*(form==='pine'&&!core?1.35:1),z+v.z*R*k*w);m.copy(v).normalize();nor.push(m.x,m.y,m.z);const f=core?.42+.16*v.y:.74+.24*v.y;col.push(f,f,f)}}
 return geometry(pos,nor,null,col)
}
const treeMeshes=[]
function trees(){
 seed=826
 const trunk=new T.CylinderGeometry(.018,.042,.56,6);trunk.translate(0,.25,0)
 const limb=new T.CylinderGeometry(.010,.02,.3,4);limb.rotateZ(.6);limb.translate(-.09,.5,0);const limb2=limb.clone().rotateY(2.3),wood=T.mergeGeometries([trunk,limb,limb2])
 const geo={};for(const f of Object.keys(LOBES))geo[f]=[crown(f),mass(f,false),mass(f,true)]
 const leaf=n=>new T.MeshStandardMaterial({map:leafTexture(n),vertexColors:true,roughness:.85,side:T.DoubleSide,alphaTest:.42,envMapIntensity:.6})
 const broad=leaf(false),narrow=leaf(true);for(const m of [broad,narrow])m.onBeforeCompile=s=>{s.fragmentShader=s.fragmentShader.replace('#include <normal_fragment_begin>','vec3 normal=normalize(vNormal);vec3 nonPerturbedNormal=normal;')}   // both sides of a leaf take the light of the crown
 const farMat=new T.MeshStandardMaterial({vertexColors:true,roughness:.95,envMapIntensity:.5}),barkMat=new T.MeshStandardMaterial({color:'#77624a',roughness:1})
 const o=new T.Object3D()
 // tiles of 180 m: trees near the camera get leaves, the rest stay simple
 const sets=[];for(const [k,t] of Object.entries({...D.trees,scrub:D.scrub})){const by=new Map();for(let i=0;i<t.length;i+=3){const c=Math.floor(t[i]/180)+','+Math.floor(t[i+1]/180);if(!by.has(c))by.set(c,[]);by.get(c).push(t[i],t[i+1],t[i+2])}for(const q of by.values())sets.push([k,q])}
 for(const [k,t] of sets){
  const z3=k.startsWith('z3_'),[form,wide,cols]=SPECIES[z3?k.slice(3):k]||SPECIES.oak,n=t.length/3,I=(g,m)=>new T.InstancedMesh(g,m,n),near=I(geo[form][0],form==='oak'?broad:narrow),far=I(geo[form][1],farMat),core=I(geo[form][2],farMat),bark=I(wood,barkMat)
  for(let i=0;i<n;i++){const x=t[i*3],y=t[i*3+1],h=t[i*3+2]*(.92+rand()*.2),a=rand()*tau;o.position.copy(W(x,y,treeLift.get(x+','+y)??ground(x,y)-.1));o.rotation.set(0,a,0);o.scale.set(h*wide,h,h*wide*(.9+rand()*.2));o.updateMatrix()
   const c=tint(choice(cols));for(const m of [near,far,core]){m.setMatrixAt(i,o.matrix);m.setColorAt(i,c)}const b=form==='olive'?1.35:1;o.scale.set(h*b,h,h*b);o.updateMatrix();bark.setMatrixAt(i,o.matrix)}
  for(const m of [near,far,bark]){m.castShadow=true;m.receiveShadow=true}
  const g=group(z3?'z3trees':k==='scrub'?'context':k==='olive_kept'||k==='wadi_tree'?'kept':'trees');g.add(near,far,core,bark);near.computeBoundingSphere();for(const m of [far,core,bark])m.boundingSphere=near.boundingSphere.clone();treeMeshes.push([near,far,core,bark])
 }
}
function treeDetail(reach){let c=false;for(const [n,f,k,b] of treeMeshes){const s=n.boundingSphere,fine=camera.position.distanceTo(s.center)-s.radius<reach;if(n.visible!==fine)c=true;n.visible=k.visible=b.visible=fine;f.visible=!fine}return c}

// ------------------------------------------------------------ walls and water
let waterMat,foamMat,wetMat,rainFall
function waterMaterials(){
 // ripples: a height field that repeats, turned into normals
 const n=128,h=(x,y)=>{let s=0;for(const [a,b,c,p] of [[1,2,1,0],[2,-3,.6,1.7],[3,5,.4,.4],[5,-4,.3,2.9],[-7,6,.2,4.1],[9,8,.13,.8]])s+=c*Math.sin(tau*(a*x+b*y)/n+p+Math.sin(tau*(b*x-a*y)/n));return s}
 const c=document.createElement('canvas');c.width=c.height=n;const g=c.getContext('2d'),im=g.createImageData(n,n);for(let y=0;y<n;y++)for(let x=0;x<n;x++){const a=(h(x-1,y)-h(x+1,y))*.9,b=(h(x,y-1)-h(x,y+1))*.9,l=Math.hypot(a,b,1);im.data.set([128+127*a/l,128+127*b/l,128+127/l,255],(y*n+x)*4)}g.putImageData(im,0,0)
 const nm=new T.CanvasTexture(c);nm.wrapS=nm.wrapT=T.RepeatWrapping
 // streaks of foam that run with the current
 const d=document.createElement('canvas');d.width=128;d.height=256;const q=d.getContext('2d'),r=rng(12);for(let i=0;i<150;i++){const x=r()*128,y=r()*256,l=18+r()*60;q.strokeStyle='rgba(255,255,255,'+(.10+r()*.42).toFixed(2)+')';q.lineWidth=.8+r()*2.6;for(const k of [0,-256]){q.beginPath();q.moveTo(x,y+k);q.bezierCurveTo(x+5,y+k+l*.3,x-5,y+k+l*.6,x+2,y+k+l);q.stroke()}}
 const fm=new T.CanvasTexture(d);fm.colorSpace=T.SRGBColorSpace;fm.wrapS=fm.wrapT=T.RepeatWrapping
 waterMat=new T.MeshStandardMaterial({color:'#4b8790',roughness:.13,metalness:.15,normalMap:nm,normalScale:new T.Vector2(.28,.28),transparent:true,opacity:.88,envMapIntensity:1.25,side:T.DoubleSide})
 foamMat=new T.MeshStandardMaterial({color:'#ffffff',map:fm,transparent:true,opacity:.8,roughness:.5,depthWrite:false,side:T.DoubleSide,polygonOffset:true,polygonOffsetFactor:-1,polygonOffsetUnits:-2})
 wetMat=new T.MeshStandardMaterial({color:'#6fb3c6',map:fm,transparent:true,opacity:.95,roughness:.1,metalness:.1,envMapIntensity:1.4,depthWrite:false,side:T.DoubleSide,polygonOffset:true,polygonOffsetFactor:-4,polygonOffsetUnits:-8})
}
class Flow{                                  // ribbons of water; v runs downstream
 constructor(){this.p=[];this.u=[]}
 quad(a,b,c,d,s0,s1,w=1){for(const [q,u,v] of [[a,0,s0],[b,w,s0],[c,w,s1],[a,0,s0],[c,w,s1],[d,0,s1]]){this.p.push(q[0]-CX,q[2]-ZB,CY-q[1]);this.u.push(u,-v)}}
 mesh(m,name,order=4){if(!this.p.length)return;const g=geometry(this.p,null,this.u);g.computeVertexNormals();const k=new T.Mesh(g,m);k.receiveShadow=true;k.renderOrder=order;group(name).add(k);return k}
}
const spouts=[]
function water(){
 waterMaterials();const A=new Flow(),F=new Flow(),B=new Flow(),G=new Flow(),S=new Batch(true)
 for(const s of D.streams){
  const n=s.map((c,i)=>{const a=s[Math.max(0,i-1)],b=s[Math.min(s.length-1,i+1)],l=dist(a,b)||1;return [-(b[1]-a[1])/l,(b[0]-a[0])/l]});let d=0
  const near=D.z3.bnd,wet=s.map(c=>inside(c,D.site)||inside(c,near)||nearest(c,D.site)<140||nearest(c,near)<140)
  for(let i=1;i<s.length;i++){if(!wet[i]){d+=dist(s[i-1],s[i]);continue}const a=s[i-1],b=s[i],l=dist(a,b),e=(k,o,h)=>[s[k][0]+n[k][0]*o,s[k][1]+n[k][1]*o,s[k][2]+h],steep=(a[2]-b[2])/(l||1)
   A.quad(e(i-1,-2.5,.42),e(i-1,2.5,.42),e(i,2.5,.42),e(i,-2.5,.42),d/5,(d+l)/5,1.3);if(steep>.05)F.quad(e(i-1,-1.5,.46),e(i-1,1.5,.46),e(i,1.5,.46),e(i,-1.5,.46),d/9,(d+l)/9,1)
   B.quad(e(i-1,-5,1.08),e(i-1,5,1.08),e(i,5,1.08),e(i,-5,1.08),d/5,(d+l)/5,2);G.quad(e(i-1,-3.4,1.12),e(i-1,3.4,1.12),e(i,3.4,1.12),e(i,-3.4,1.12),d/9,(d+l)/9,1.6);d+=l}
  // boulders along the bed
  for(let i=1;i<s.length;i++)if(wet[i]&&rand()<.55){const o=(rand()<.5?-1:1)*(2.3+rand()*1.6),q=[s[i][0]+n[i][0]*o,s[i][1]+n[i][1]*o],r=.28+rand()*.5;S.post(q,ground(...q)-.3,r*1.1,r*1.1,pick_(rand,['#cfc4a8','#bdb196','#d9cfb6']),6,r*.55)}
 }
 // check dams: level walls with a notch in the middle, where the water falls
 for(const [x,y,deg,z] of D.dams){const a=deg*rad,c=[x,y];for(const s of [-1,1]){S.box(at(c,a,0,s*4.1),z-1.6,a,1.3,5.8,3.1,'#d9cba8');S.box(at(c,a,0,s*4.1),z+1.5,a,1.5,5.9,.16,'#f0e7cf')}S.box(c,z-1.6,a,1.2,2.6,2.68,'#cdbf9d');S.box(at(c,a,1.5,0),z-1.2,a,2,3.4,1.35,'#c6b793')
  const q=(u,v,h)=>[...at(c,a,u,v),z+h];A.quad(q(-1,-1.15,1.17),q(-1,1.15,1.17),q(.68,1.15,1.13),q(.68,-1.15,1.13),0,.4);F.quad(q(-.6,-1.1,1.18),q(-.6,1.1,1.18),q(.68,1.1,1.15),q(.68,-1.1,1.15),0,.2);F.quad(q(.68,-1.1,1.15),q(.68,1.1,1.15),q(1.1,1.25,.3),q(1.1,-1.25,.3),.2,.5);F.quad(q(1.1,-1.3,.3),q(1.1,1.3,.3),q(3.6,1.7,.5),q(3.6,-1.7,.5),.5,.9)
  G.quad(q(.68,-1.15,1.3),q(.68,1.15,1.3),q(1.6,1.5,.9),q(1.6,-1.5,.9),0,.4)}
 const P=new Flow(),R=new Batch();for(const w of D.water){
  if(w.k==='pool'){const t=T.ShapeUtils.triangulateShape(w.r.map(p=>new T.Vector2(...p)),[]);for(const f of t)for(const i of f){P.p.push(w.r[i][0]-CX,w.z-ZB,CY-w.r[i][1]);P.u.push(w.r[i][0]/6,w.r[i][1]/6)}
   for(let i=0;i<10;i++){const p=choice(w.r);if(rand()<.6)for(let k=0;k<7;k++){const q=at(p,rand()*tau,rand()*.55,0);R.post(q,ground(...q)-.2,.035,1+rand()*.9,choice(['#7f9c48','#93a656','#6b8a40','#b3a465']),3,.012)}}}
  else{const z=ground(...w.c)+.26;R.cap([w.r],z,'#6f8f4a');for(let i=0;i<14;i++){const a=rand()*tau,d=Math.sqrt(rand())*2.2,q=[w.c[0]+Math.cos(a)*d,w.c[1]+Math.sin(a)*d];R.post(q,z,.16,.5+rand()*.5,choice(['#87a552','#a29a5c','#9b6ea0','#6f8f4a']),5,.3)}}}
 A.mesh(waterMat,'water');P.mesh(waterMat,'water');F.mesh(foamMat,'water',5);B.mesh(waterMat,'flood');G.mesh(foamMat,'flood',5);S.flush('water');R.flush('trees')
 // rain on the streets: it runs down the gutters of the stairs and falls through spouts beside the arches
 const H=new Flow(),V=new Flow()
 for(const g of gutters){if(!g)continue;const f=g.f.slice();let z=q=>q.z??surf(...q.c)+.1;if(z(f[0])<z(f[f.length-1]))f.reverse();let d=0
  for(let i=1;i<f.length;i++){const a=f[i-1],b=f[i],l=dist(a.c,b.c),e=(q,o)=>{const x=q.c[0]+q.n[0]*o,y=q.c[1]+q.n[1]*o;return [x,y,q.z!==undefined?q.z:surf(x,y)+.13]}
   if(!(g.c&&CAR.some(s=>s.w&&false)))H.quad(e(a,g.u-g.w/2),e(a,g.u+g.w/2),e(b,g.u+g.w/2),e(b,g.u-g.w/2),d/5,(d+l)/5,.35);d+=l}}
 for(const [x,y,nx,ny,z] of spouts){const r=(o,h,s)=>[x+nx*o-ny*s,y+ny*o+nx*s,h],g=Math.max(ground(x+nx*1.9,y+ny*1.9),z-14);for(let i=0;i<5;i++){const u=i/5,v=(i+1)/5,p=(t,s)=>r(.75+1.15*Math.sqrt(t),lerp(z,g,t),s*(.10+.16*t));V.quad(p(u,-1),p(u,1),p(v,1),p(v,-1),u*.7,v*.7,.3)}}
 H.mesh(wetMat,'flood',5);V.mesh(foamMat,'flood',6)
 // falling drops around the viewer
 const N=small?2200:5200,v=[],e=[];for(let i=0;i<N;i++){const p=[rand(),rand(),rand()];v.push(...p,...p);e.push(0,1)}
 const g=new T.BufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute(v,3));g.setAttribute('end',new T.Float32BufferAttribute(e,1))
 rainFall=new T.LineSegments(g,new T.ShaderMaterial({transparent:true,depthWrite:false,uniforms:{t:{value:0},c:{value:new T.Vector3()},size:{value:120}},
  vertexShader:'attribute float end;uniform float t,size;uniform vec3 c;varying float a;void main(){vec3 b=vec3(size,size*.7,size),p=position*b;p.y-=t*(.55+.25*position.x)*size*.9;p.x+=t*size*.07;p=mod(p-c+b*.5,b)-b*.5+c;p.y+=end*size*.022;p.x-=end*size*.0016;a=.16+.5*end;gl_Position=projectionMatrix*viewMatrix*vec4(p,1.);}',
  fragmentShader:'varying float a;void main(){gl_FragColor=vec4(.86,.92,.96,a);}'}));rainFall.frustumCulled=false;rainFall.renderOrder=20;group('flood').add(rainFall)
}
function flow(dt,t){if(!waterMat)return;waterMat.normalMap.offset.y=(waterMat.normalMap.offset.y+dt*(raining?.42:.20))%1;foamMat.map.offset.y=(foamMat.map.offset.y+dt*(raining?.75:.38))%1;if(raining){const u=rainFall.material.uniforms,d=camera.position.distanceTo(controls.target);u.t.value=(u.t.value+dt)%4000;u.size.value=walk?46:clamp(d*.75,60,900);const v=new T.Vector3();camera.getWorldDirection(v);u.c.value.copy(camera.position).addScaledVector(v,u.size.value*.42)}}
function fieldWorks(){
 const S=new Batch(true),V=new Batch()
 for(const w of D.walls){
  if(w.k==='terrace')S.wall(w.p,.55,w.s==='r'?.55:.7,w.s==='r'?'#c9b48a':'#d9c79f',w.s==='r'?'#dccba3':'#ebdfc0',.8)
  else if(w.k==='lavender')walkLine(w.p,.75,(q,a)=>{const p=at(q,a,0,(rand()-.5)*.3),z=ground(...p)-.08;V.post(p,z,.42,.34,choice(['#7a8f5c','#869a66']),6,.3);V.post(p,z+.3,.3,.3,choice(['#8a6bbd','#9d7fd0','#765aa8']),6,.08)})
  else if(w.k==='bund')S.wall(w.p,.4,.42,'#cdbb95','#e0d2ae',.4)
  else if(w.k==='vine_row'){V.wall(w.p,.55,1.25,'#5f7c36','#7d9a48',0)
   for(let i=1;i<w.p.length;i++){const q=w.p[i-1];V.box(q,ground(...q),0,.1,.1,1.5,'#8d6e4c')}}
 }
 S.flush('walls');V.flush('trees')
}
