// Zone 03, the eco-adventure park. Everything between the marks is the Zone 03 team's own code: build_atlas.py copies
// their building rules and their data out of docs/zone3_3d.html, and this file only sets them on the shared ground.
const Z3={items:[],trails:[],steps:0,panels:0,trees:0}
function zone3(THREE){
 const Q=D.z3,ox=Q.ox,oy=Q.oy,T={...Q,oz:ZB,lc:bytes(Q.lc),slp:bytes(Q.slp)}
 const sampleZ=(x,z)=>surf(x+ox,oy-z)-ZB
 const cell=(x,z)=>{const u=(x-T.x0)/(T.x1-T.x0),v=(T.z0-z)/(T.z0-T.z1);return u<0||u>1||v<0||v>1?-1:Math.round(v*(T.ny-1))*T.nx+Math.round(u*(T.nx-1))}
 const sampleLC=(x,z)=>{const k=cell(x,z);return k<0?0:T.lc[k]},sampleSlope=(x,z)=>{const k=cell(x,z);return k<0?0:T.slp[k]}
 const mulberry32=rng
 const seat=p=>[p[0],sampleZ(p[0],p[2]),p[2]],local=p=>[p[0]+ox,oy-p[2]]
 const DATA={bnd:[],contours:[],wadis:Q.wadis,trails:Q.trails.map(t=>({...t,pts:t.pts.map(seat)})),walls:[],facs:Q.facs.map(f=>({...f,c:seat(f.c)})),trees:Q.trees.map(seat)}
 const G={};for(const k of ['trails','kiosks','lounges','facs','trees','walls','cont','hw','solar','stations'])G[k]=new THREE.Group()
 let pickables=[];const ROADS=p=>D.roads.some(r=>r.w>3&&nearest(p,r.p)<4.5)
 // their trees grow in the same way as ours
 const PLANT=(pines,olives,oaks,cypresses)=>{for(const [k,l,h] of [['pine',pines,10.4],['olive',olives,6.2],['oak',oaks,8.2],['cypress',cypresses,11.5]]){const t=D.trees['z3_'+k]=[];for(const p of l){const q=local(p);if(!NEAR_HOUSE(q))t.push(q[0],q[1],p[3]*h)}Z3.trees+=t.length/3}return {}}
 const NEAR_HOUSE=q=>[...Q.facs,...Q.lounges,...Q.kiosks].some(f=>dist(local(f.c),q)<9)
/*ZONE3_RULES*/
 Object.assign(STATE,{pathW:2.5,kscale:.68,ribs:9})
 G.facs.children.forEach(g=>g.scale.setScalar(.62))
 MAT.violet.color.set(KIT.violet);MAT.pv.color.set('#1c2f52');for(const g of G.facs.children)g.traverse(o=>{if(o.isMesh&&o.material.color.getHexString()==='c86a3d')o.material.color.set('#b5794f')})
 // their terrace walls, laid on the ground in the same dry stone as ours and open where a path or street passes
 const V=new Batch(true),paths=Q.trails.map(t=>t.pts.map(local));for(const w of Q.walls){let r=[];const end=()=>{if(r.length>1)V.wall(r,.6,w.h*.8,'#d3c29a','#e8dcbd',.9);r=[]};const l=w.pts.map(local);for(let i=1;i<l.length;i++){const n=Math.max(1,Math.ceil(dist(l[i-1],l[i])/3));for(let k=i>1?1:0;k<=n;k++){const p=mix(l[i-1],l[i],k/n);if(paths.some(t=>nearest(p,t)<2.6)||onCar(p,1.5)||ROADS(p))end();else r.push(p)}}end()}V.flush('zone3')
 const ws=buildProceduralWalkwaysAndStairs();Z3.steps=ws.steps
 const styles=['vault','timber','cantilever','butterfly']
 Q.kiosks.forEach((k,i)=>{const c=seat(k.c);Z3.items.push({p:local(c),r:6,tag:k.code,title:k.name_en,ar:k.name_ar,desc:'Kiosk on trail '+k.trail+' of the eco-adventure park.',rows:[['Trail',k.trail],['Level',k.lvl]]})
  if(Q.facs.some(f=>dist([f.c[0],f.c[2]],[c[0],c[2]])<6))return               // this one is a counter inside a building
  G.kiosks.add(buildProceduralKiosk(styles[i%4],c[0],c[1]+.3,c[2],k.ang,STATE.kscale,{}))})
 Q.lounges.forEach(l=>{const c=seat(l.c),g=buildProceduralLounge({...l,c},STATE.ribs);g.scale.setScalar(.72);G.lounges.add(g);Z3.items.push({p:local(c),r:7,tag:l.code,title:l.name_en,ar:l.name_ar,desc:'Pergola rest place of the eco-adventure park.',rows:[['Seats',l.seats]]})})
 Q.facs.forEach(f=>Z3.items.push({p:local(f.c),r:6,tag:'Zone 03',title:f.name,ar:'',desc:'Building of the eco-adventure park, drawn by the Zone 03 team.',rows:[['Height',f.h+' m']]}))
 buildProceduralTrailHardware();buildProceduralForest(4,STATE.seed);Z3.panels=buildProceduralSolar()
 for(const c of G.hw.children){
  if(c.isInstancedMesh){c.geometry.scale(.42,.42,.42);c.geometry.translate(0,-.85,0)}
  else if(c.isLineSegments)c.position.y=-1.7
  else{const e=s=>sampleZ(c.position.x+Math.cos(c.rotation.y)*5.6*s,c.position.z-Math.sin(c.rotation.y)*5.6*s);c.scale.set(.72,.72,.5);c.position.y=Math.max(e(1),e(-1))+.35}
 }
 for(const t of DATA.trails)Z3.trails.push({i:t.code,n:t.name_en,ar:t.name_ar,d:t.diff,l:t.len,p:t.pts.map(local)})
 // one draw call per material
 const out=new THREE.Group();out.position.set(ox-CX,0,CY-oy)
 const by=new Map();for(const k of ['trails','kiosks','lounges','facs','walls','hw','solar']){const g=G[k];g.updateMatrixWorld(true);g.traverse(o=>{
  if(o.isInstancedMesh||o.isLineSegments)return
  if(!o.isMesh)return;const q=o.geometry.index?o.geometry.toNonIndexed():o.geometry.clone();q.applyMatrix4(o.matrixWorld);for(const a of Object.keys(q.attributes))if(a!=='position'&&a!=='normal')q.deleteAttribute(a);if(!by.has(o.material))by.set(o.material,[]);by.get(o.material).push(q)})
  for(const o of g.children.filter(o=>o.isInstancedMesh||o.isLineSegments)){o.receiveShadow=true;out.add(o)}}
 for(const [m,l] of by){const o=new THREE.Mesh(THREE.mergeGeometries(l),m);m.side=THREE.DoubleSide;o.castShadow=!m.transparent;o.receiveShadow=true;out.add(o)}
 group('zone3').add(out)
 // the reflection pond of the valley park
 const wet=[];for(let k=0;k<T.lc.length;k++)if(T.lc[k]===6)wet.push([T.x0+(k%T.nx)/(T.nx-1)*(T.x1-T.x0)+ox,oy-(T.z0-Math.floor(k/T.nx)/(T.ny-1)*(T.z0-T.z1))])
 if(wet.length){const c=[wet.reduce((s,p)=>s+p[0],0)/wet.length,wet.reduce((s,p)=>s+p[1],0)/wet.length],r=Math.sqrt(wet.length*(T.x1-T.x0)/(T.nx-1)*(T.z0-T.z1)/(T.ny-1)/pi);Z3.pond={c,r}}
}
