// Data, scene, terrain and the painted site plan that lies on it.
const $=id=>document.getElementById(id),all=s=>[...document.querySelectorAll(s)]
const D=JSON.parse($('data').textContent)
const pi=Math.PI,tau=pi*2,rad=pi/180
const clamp=(v,a,b)=>Math.max(a,Math.min(b,v)),lerp=(a,b,t)=>a+(b-a)*t
const dist=(a,b)=>Math.hypot(a[0]-b[0],a[1]-b[1]),mix=(a,b,t)=>[lerp(a[0],b[0],t),lerp(a[1],b[1],t)]
const at=(p,a,u,v)=>[p[0]+u*Math.cos(a)-v*Math.sin(a),p[1]+u*Math.sin(a)+v*Math.cos(a)]
const pairs=f=>{const o=[];for(let i=0;i<f.length;i+=2)o.push([f[i],f[i+1]]);return o}
let seed=289
const rand=()=>{seed=seed+0x6D2B79F5|0;let t=Math.imul(seed^seed>>>15,1|seed);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296}
const choice=a=>a[Math.floor(rand()*a.length)]
const eachEdge=(r,fn)=>{for(let i=0;i<r.length;i++){const a=r[i],b=r[(i+1)%r.length],l=dist(a,b);if(l>.05)fn(a,b,l,Math.atan2(b[1]-a[1],b[0]-a[0]),i)}}
const inside=(p,r)=>{let c=false;for(let i=0,j=r.length-1;i<r.length;j=i++){const a=r[i],b=r[j];if((a[1]>p[1])!==(b[1]>p[1])&&p[0]<(b[0]-a[0])*(p[1]-a[1])/(b[1]-a[1])+a[0])c=!c}return c}
const centre=r=>{let x=0,y=0,s=0;for(let i=0,j=r.length-1;i<r.length;j=i++){const k=r[j][0]*r[i][1]-r[i][0]*r[j][1];x+=(r[j][0]+r[i][0])*k;y+=(r[j][1]+r[i][1])*k;s+=k}return s?[x/(3*s),y/(3*s)]:r[0]}
const nearest=(p,l)=>{let m=1e9;for(let i=1;i<l.length;i++){const a=l[i-1],b=l[i],dx=b[0]-a[0],dy=b[1]-a[1],t=clamp(((p[0]-a[0])*dx+(p[1]-a[1])*dy)/(dx*dx+dy*dy||1),0,1);m=Math.min(m,Math.hypot(a[0]+dx*t-p[0],a[1]+dy*t-p[1]))}return m}

const bytes=s=>Uint8Array.from(atob(s),c=>c.charCodeAt(0))
const [X0,Y0,X1,Y1]=D.ext,NX=D.nx,NY=D.ny,STEP=D.step
const HG=(()=>{const u=new Uint16Array(bytes(D.h).buffer),f=new Float32Array(u.length);for(let i=0;i<f.length;i++)f[i]=D.h0+u[i]*D.hs;return f})()
delete D.h
const SLOPE=bytes(D.slope.d)
const CX=900,CY=480,ZB=D.h0
const W=(x,y,z)=>new T.Vector3(x-CX,z-ZB,CY-y)
// height of the finished ground, on the same triangles the terrain is drawn with
function ground(x,y){
 const u=clamp((x-X0)/STEP,0,NX-1.001),v=clamp((y-Y0)/STEP,0,NY-1.001),i=u|0,j=v|0,a=u-i,b=v-j,k=j*NX+i
 return a+b<=1?HG[k]+(HG[k+1]-HG[k])*a+(HG[k+NX]-HG[k])*b:HG[k+NX+1]+(HG[k+NX]-HG[k+NX+1])*(1-a)+(HG[k+1]-HG[k+NX+1])*(1-b)
}
const slopeClass=(x,y)=>{const i=Math.floor((x-X0)/D.slope.step),j=Math.floor((y-Y0)/D.slope.step);return i<0||j<0||i>=D.slope.nx||j>=D.slope.ny?0:SLOPE[j*D.slope.nx+i]}

for(const b of D.buildings){b.r=pairs(b.r);b.c=centre(b.r);if(b.r2)b.r2=pairs(b.r2);b.top=b.z+(b.t==='H1'?4:b.a*3.4)
 b.box=[Math.min(...b.r.map(p=>p[0])),Math.min(...b.r.map(p=>p[1])),Math.max(...b.r.map(p=>p[0])),Math.max(...b.r.map(p=>p[1]))]}
for(const k of ['plots','public','courts','water','context'])for(const f of D[k]){f.r=pairs(f.r);f.c=centre(f.r)}
for(const k of ['slabs','fields'])for(const f of D[k])f.r=f.r.map(pairs)
for(const k of ['streets','walls','roads','mesh'])for(const f of D[k])f.p=pairs(f.p)
const triples=f=>{const o=[];for(let i=0;i<f.length;i+=3)o.push([f[i],f[i+1],f[i+2]]);return o}
D.streams=D.streams.map(triples);D.z3.bnd=pairs(D.z3.bnd);D.site=pairs(D.site);D.route.p=pairs(D.route.p)
const CAR=D.streets.filter(s=>s.c>0&&s.t!=='farm')
const boxOf=p=>{let a=1e9,b=1e9,c=-1e9,d=-1e9;for(const q of p){a=Math.min(a,q[0]);b=Math.min(b,q[1]);c=Math.max(c,q[0]);d=Math.max(d,q[1])}return [a,b,c,d]}
// level of a street deck where it stands on open arches, otherwise null
for(const v of D.via){v.box=boxOf(v.c)}
function deckAt(x,y,grow=.4){
 for(const v of D.via){const g=v.w+grow,n=v.c.length-1;if(x<v.box[0]-g||y<v.box[1]-g||x>v.box[2]+g||y>v.box[3]+g)continue
  let m=1e9,z=0;for(let i=1;i<=n;i++){const a=v.c[i-1],b=v.c[i],dx=b[0]-a[0],dy=b[1]-a[1],t=((x-a[0])*dx+(y-a[1])*dy)/(dx*dx+dy*dy||1);if(i===1&&t<-.3||i===n&&t>1.3)continue
   const u=clamp(t,0,1),d=Math.hypot(a[0]+dx*u-x,a[1]+dy*u-y);if(d<m){m=d;z=lerp(a[2],b[2],u)}}
  if(m<g)return z}
 return null}
// level people and cars stand on
const surf=(x,y)=>{const z=deckAt(x,y),g=ground(x,y);return z===null?g:Math.max(z,g)}

// ------------------------------------------------------------ scene
let renderer,scene,camera,sun,sky,dome,rules_=false
const regions=[]                             // the ground is painted in square sheets, so that it stays sharp
const groups={},group=k=>{if(!groups[k]){groups[k]=new T.Group();scene.add(groups[k])}return groups[k]}
const small=matchMedia('(max-width:760px)').matches

function makeScene(){
 renderer=new T.WebGLRenderer({canvas:$('web'),antialias:true,powerPreference:'high-performance'})
 renderer.shadowMap.enabled=true;renderer.shadowMap.type=T.PCFSoftShadowMap;renderer.shadowMap.autoUpdate=false
 renderer.toneMapping=T.NeutralToneMapping;renderer.toneMappingExposure=.97
 scene=new T.Scene();scene.fog=new T.Fog('#dde6e6',1500,5200)
 camera=new T.PerspectiveCamera(30,1,1,12000)
 // sky: a soft gradient with thin cloud; it also lights the scene and shows in glass and water
 dome=new T.Mesh(new T.SphereGeometry(8000,32,20),new T.ShaderMaterial({side:T.BackSide,depthWrite:false,fog:false,toneMapped:false,uniforms:{top:{value:new T.Color('#7fa9cf')},low:{value:new T.Color('#dde6e6')},cloud:{value:.5},sunDir:{value:new T.Vector3(0,1,0)},glow:{value:new T.Color('#fff1d6')}},
  vertexShader:'varying vec3 d;void main(){d=normalize(position);gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
  fragmentShader:`varying vec3 d;uniform vec3 top,low,sunDir,glow;uniform float cloud;
   float h(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}float n(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x),f.y);}
   float fbm(vec2 p){float a=.5,s=0.;for(int i=0;i<5;i++){s+=a*n(p);p=p*2.03+7.1;a*=.5;}return s;}
   void main(){vec3 v=normalize(d);float u=max(v.y,0.);vec3 c=mix(low,top,pow(u,.55));float s=max(dot(v,sunDir),0.);c=mix(c,glow,.35*pow(s,10.)+.5*pow(s,300.));
    if(v.y>.01){vec2 p=v.xz/(v.y+.18)*1.5;float k=smoothstep(1.02-cloud*.72,1.32-cloud*.55,fbm(p)*1.55);c=mix(c,mix(vec3(1.),low,.25+.55*step(.9,cloud)),k*.75*smoothstep(.01,.22,v.y));}
    gl_FragColor=vec4(c,1.);
    #include <colorspace_fragment>
   }`}));dome.frustumCulled=false;dome.renderOrder=-10;scene.add(dome)
 sky=new T.HemisphereLight('#e2eef8','#b09a72',.75);scene.add(sky)
 sun=new T.DirectionalLight('#fff1d8',2.9);sun.castShadow=true
 sun.shadow.mapSize.setScalar(small?2048:4096);sun.shadow.bias=-.0004;sun.shadow.normalBias=.35
 scene.add(sun,sun.target)
}
let pmrem,envRT
function environment(){                      // reflections come from the same sky
 pmrem=pmrem||new T.PMREMGenerator(renderer);const s=new T.Scene(),m=dome.material.clone();m.uniforms=T.UniformsUtils.clone(dome.material.uniforms)
 s.add(new T.Mesh(dome.geometry,m));const g=new T.Mesh(new T.CircleGeometry(7000,24),new T.MeshBasicMaterial({color:'#a3946f'}));g.rotation.x=-pi/2;g.position.y=-60;s.add(g)
 const old=envRT;envRT=pmrem.fromScene(s,0,1,9000);scene.environment=envRT.texture;old?.dispose();m.dispose()
}

// ------------------------------------------------------------ painted plan
const INK={olive_kept:'#ab9560',riparian:'#7c9150',oak_slope:'#a9a062',orchard:'#a5944c',vines:'#a08555',gardens:'#8f9b4c'}
const LAND={residential:'#c2b27f',mixed_use:'#cfae78'}
const SITEKIND={square:'#e2d3ad',saha:'#e2d3ad',theatre:'#c3b985',school:'#cdbf98',parking:'#a8a394',guesthouse:'#c2b47f',press:'#c6ad78'}
function canvasFor(scale,[a,b,c_,d]){const c=document.createElement('canvas');c.width=Math.round((c_-a)*scale);c.height=Math.round((d-b)*scale)
 const g=c.getContext('2d');g.setTransform(scale,0,0,-scale,-a*scale,d*scale);g.lineJoin='round';g.lineCap='round';return [c,g]}
const trace=(g,rings)=>{g.beginPath();for(const r of rings){r.forEach((p,i)=>i?g.lineTo(p[0],p[1]):g.moveTo(p[0],p[1]));g.closePath()}}
const fill=(g,rings,c)=>{trace(g,rings);g.fillStyle=c;g.fill('evenodd')}
const stroke=(g,p,c,w,dash=[])=>{g.beginPath();p.forEach((q,i)=>i?g.lineTo(q[0],q[1]):g.moveTo(q[0],q[1]));g.strokeStyle=c;g.lineWidth=w;g.setLineDash(dash);g.stroke();g.setLineDash([])}

function speckle(g,w,h,n,a){                // fine grain so that large fields do not read as flat colour
 const t=document.createElement('canvas');t.width=t.height=256;const q=t.getContext('2d'),im=q.createImageData(256,256)
 for(let i=0;i<im.data.length;i+=4){const v=rand()<.5?0:255;im.data[i]=im.data[i+1]=im.data[i+2]=v;im.data[i+3]=rand()*a}
 q.putImageData(im,0,0);g.save();g.setTransform(1,0,0,1,0,0);g.fillStyle=g.createPattern(t,'repeat');g.fillRect(0,0,w,h);g.restore()
}
let bare=null
function naturalGround(g){
 if(bare){g.imageSmoothingEnabled=true;g.imageSmoothingQuality='high';g.drawImage(bare,X0-STEP/2,Y0-STEP/2,NX*STEP,NY*STEP);return}
 const c=document.createElement('canvas');c.width=NX;c.height=NY;const q=c.getContext('2d'),im=q.createImageData(NX,NY)
 // soil and dry grass follow the slope; the steepest ground shows limestone beds along the contour
 for(let j=0;j<NY;j++)for(let i=0;i<NX;i++){
  const e=Math.min(i,NX-2),n=Math.min(j,NY-2),k=n*NX+e,dx=(HG[k+1]-HG[k])/STEP,dy=(HG[k+NX]-HG[k])/STEP,s=Math.hypot(dx,dy),z=HG[k]
  const bed=Math.sin(z*1.55+Math.sin(i*.11)*.8+Math.sin(j*.09)*.9)
  const rock=clamp((s-.50)*2.6,0,1)*clamp(.45+bed*.75,0,1),grass=clamp(.5+.5*Math.sin(i*.031+1.7*Math.sin(j*.023+.6)+.9*Math.sin((i+1.6*j)*.019)),0,1)
  const o=(j*NX+i)*4;im.data[o]=lerp(lerp(190,170,grass),214,rock);im.data[o+1]=lerp(lerp(163,163,grass),198,rock);im.data[o+2]=lerp(lerp(108,100,grass),160,rock);im.data[o+3]=255
 }
 q.putImageData(im,0,0);bare=c;naturalGround(g)
}
// contour lines every 5 m, stronger every 25 m
function contours(g,ink,strong,b_){
 const i0=Math.max(0,Math.floor((b_[0]-X0)/STEP)-1),i1=Math.min(NX-1,Math.ceil((b_[2]-X0)/STEP)+1),j0=Math.max(0,Math.floor((b_[1]-Y0)/STEP)-1),j1=Math.min(NY-1,Math.ceil((b_[3]-Y0)/STEP)+1)
 for(const big of [0,1]){g.beginPath();for(let j=j0;j<j1;j++)for(let i=i0;i<i1;i++){
  const k=j*NX+i,a=HG[k],b=HG[k+1],c=HG[k+NX+1],d=HG[k+NX],lo=Math.min(a,b,c,d),hi=Math.max(a,b,c,d)
  for(let z=Math.ceil(lo/5)*5;z<hi;z+=5){if((z%25===0)!=big)continue;const x=X0+i*STEP,y=Y0+j*STEP,q=[];const t=(u,v,p,r)=>{if((u<=z)!==(v<=z)){const f=(z-u)/(v-u);q.push([p[0]+(r[0]-p[0])*f,p[1]+(r[1]-p[1])*f])}}
   t(a,b,[x,y],[x+STEP,y]);t(b,c,[x+STEP,y],[x+STEP,y+STEP]);t(c,d,[x+STEP,y+STEP],[x,y+STEP]);t(d,a,[x,y+STEP],[x,y]);for(let n=0;n+1<q.length;n+=2){g.moveTo(...q[n]);g.lineTo(...q[n+1])}}}
  g.strokeStyle=big?strong:ink;g.lineWidth=big?.9:.5;g.stroke()}
}
const touches=(p,b,pad=12)=>{const q=p.box_||(p.box_=boxOf(p));return q[0]<b[2]+pad&&q[2]>b[0]-pad&&q[1]<b[3]+pad&&q[3]>b[1]-pad}
function drawStreets(g,rules,b){
 const by=t=>D.streets.filter(s=>t.includes(s.t)&&touches(s.p,b))
 for(const s of by(['trail','steps']))stroke(g,s.p,rules?'#7b8f5f':'#e4d3a6',s.w*.95)
 for(const s of by(['farm']))stroke(g,s.p,'#d9c394',4)
 for(const s of by(['stair','walk'])){stroke(g,s.p,'#cdbf9d',s.w*.8);stroke(g,s.p,'#e9dfc6',s.w*.55)}
 const hara=by(['main','local','existing'])
 for(const s of hara)stroke(g,s.p,s.t==='existing'?'#c9b98f':'#e7dcc2',s.t==='existing'?8.6:s.w)
 for(const s of hara)stroke(g,s.p,rules?'#8b8b86':'#7d7f80',s.c)
}
const LANDCOVER=[null,'#8a9657','#a5985f','#c0a56b','#8fae5a','#b79a62','#6fa6a8']   // Zone 03: forest, grove, adventure, valley park, solar reserve, pond
let z3Cover=null
function zone3Ground(g){
 const z=D.z3;if(!z3Cover){const c=document.createElement('canvas');c.width=z.nx;c.height=z.ny;const q=c.getContext('2d'),im=q.createImageData(z.nx,z.ny),lc=bytes(z.lc);for(let k=0;k<lc.length;k++){const h=LANDCOVER[lc[k]];if(h)im.data.set([1,3,5].map(i=>parseInt(h.slice(i,i+2),16)).concat(175),k*4)}q.putImageData(im,0,0);z3Cover=c}
 // rows run from south to north, as the canvas does here
 g.imageSmoothingEnabled=true;g.drawImage(z3Cover,z.x0+z.ox,-z.z0+z.oy,z.x1-z.x0,z.z0-z.z1)
}
function paintPlan(b){
 const scale=small?1:2.2,[c,g]=canvasFor(scale,b),on=p=>touches(p,b)
 naturalGround(g);zone3Ground(g)
 for(const r of D.roads)if(on(r.p))stroke(g,r.p,r.w>3?'#8f8d86':'#d3c194',r.w)
 for(const f of D.fields)if(on(f.r[0])){g.globalAlpha=f.k==='oak_slope'?.28:f.k==='olive_kept'?.72:.62;fill(g,f.r,INK[f.k]);g.globalAlpha=1}
 contours(g,'rgba(96,84,54,.16)','rgba(84,70,40,.30)',b)
 // each terrace: a pale lip of stone and the shade under it, so that the contours read from far away
 for(const w of D.walls)if(w.k==='terrace'&&on(w.p)){g.globalAlpha=.42;stroke(g,w.p,'#6f5a36',3.4);g.globalAlpha=.75;stroke(g,w.p,'#dcc99c',1.5)}
 for(const w of D.walls)if(w.k==='lavender'&&on(w.p)){g.globalAlpha=.7;stroke(g,w.p,'#8d74b4',2.4)}g.globalAlpha=1
 // damp green banks and a gravel bed along every stream
 for(const r of D.streams)if(on(r)){g.globalAlpha=.3;stroke(g,r,'#6f8f45',22);stroke(g,r,'#6f8f45',14);g.globalAlpha=1;stroke(g,r,'#b9ae8f',7.5);stroke(g,r,'#a39a80',4.6)}
 for(const p of D.public)if(on(p.r))fill(g,[p.r],SITEKIND[p.k]||'#8ea556')
 for(const p of D.plots)if(on(p.r)){fill(g,[p.r],LAND[p.u]||LAND.residential);stroke(g,[...p.r,p.r[0]],'#a89668',.35)}
 for(const p of D.courts)if(on(p.r))fill(g,[p.r],'#dfcfa6')
// between the houses the ground is paved from wall to wall
 g.globalAlpha=.9;for(const q of D.buildings)if(q.u!=='grove_house'&&q.u!=='forest_cabin'&&on(q.r))stroke(g,[...q.r,q.r[0]],'#d8ccad',6.5);g.globalAlpha=1
 drawStreets(g,false,b)
 // the wadi floor runs on under the arches
 for(const v of D.via)if(touches(v.c,b)){const l=v.c.slice(1,-1);stroke(g,l,'#a9a07c',v.w*2+2.5);stroke(g,l,'#978c68',v.w*2-3);for(const r of D.streams)if(touches(r,boxOf(l)))stroke(g,r,'#a39a80',5)}
 for(const q of D.buildings)if(on(q.r)){if(q.u==='grove_house'||q.u==='forest_cabin'){g.globalAlpha=.5;stroke(g,[...q.r,q.r[0]],'#cdbb8d',3);g.globalAlpha=1}g.globalAlpha=.25;stroke(g,[...q.r,q.r[0]],'#57492f',2.2);g.globalAlpha=1}
 for(const t of Object.values(D.trees))for(let i=0;i<t.length;i+=3){if(t[i]<b[0]-5||t[i]>b[2]+5||t[i+1]<b[1]-5||t[i+1]>b[3]+5)continue;g.fillStyle='rgba(80,84,48,.20)';g.beginPath();g.arc(t[i],t[i+1],t[i+2]*.42,0,tau);g.fill()}
 // ground outside the three zones steps back
 g.save();g.beginPath();g.rect(b[0]-9,b[1]-9,b[2]-b[0]+18,b[3]-b[1]+18);for(const o of [D.site,D.z3.bnd]){o.forEach((p,i)=>i?g.lineTo(p[0],p[1]):g.moveTo(p[0],p[1]));g.closePath()}g.fillStyle='rgba(186,186,160,.42)';g.fill('evenodd');g.restore()
 speckle(g,c.width,c.height,0,26)
 const t=new T.CanvasTexture(c);t.colorSpace=T.SRGBColorSpace;t.anisotropy=Math.min(8,renderer.capabilities.getMaxAnisotropy());return t
}
// slope classes of Sheet 43 and everything that may not be built on
const SLOPES=['#e9e6da','#f4e7a8','#f0b765','#d9774a','#8d3b3b']
function paintRules(b){
 const [c,g]=canvasFor(small?.6:1.1,b)
 g.fillStyle=SLOPES[0];g.fillRect(b[0],b[1],b[2]-b[0],b[3]-b[1])
 const s=D.slope.step,n=D.slope.nx,m=D.slope.ny,t=document.createElement('canvas');t.width=n;t.height=m;const q=t.getContext('2d'),im=q.createImageData(n,m),rgb=SLOPES.map(h=>[1,3,5].map(k=>parseInt(h.slice(k,k+2),16)))
 for(let k=0;k<n*m;k++){const h=rgb[SLOPE[k]];im.data.set([h[0],h[1],h[2],SLOPE[k]?255:0],k*4)}
 q.putImageData(im,0,0);g.save();g.beginPath();for(const o of [D.site,D.z3.bnd]){o.forEach((p,i)=>i?g.lineTo(p[0],p[1]):g.moveTo(p[0],p[1]));g.closePath()}g.clip();g.imageSmoothingEnabled=false;g.drawImage(t,X0,Y0,n*s,m*s);g.restore();contours(g,'rgba(60,40,30,.22)','rgba(60,40,30,.4)',b)
 for(const f of D.fields)if(touches(f.r[0],b)){if(f.k==='olive_kept'){g.globalAlpha=.8;fill(g,f.r,'#6f8f58');g.globalAlpha=1}else if(f.k==='riparian')fill(g,f.r,'#5f9aa0')}
 drawStreets(g,true,b)
 const x=new T.CanvasTexture(c);x.colorSpace=T.SRGBColorSpace;x.anisotropy=4;return x
}
let grainTex
function grained(mat,per){                   // a tiled grain keeps the surface crisp when the camera is near
 mat.onBeforeCompile=s=>{s.uniforms.grain={value:grainTex};s.fragmentShader=s.fragmentShader.replace('#include <common>','#include <common>\nuniform sampler2D grain;').replace('#include <map_fragment>','#include <map_fragment>\n float gr=texture2D(grain,vMapUv*'+per.toFixed(2)+').r*.6+texture2D(grain,vMapUv*'+(per*.137).toFixed(2)+').r*.4;diffuseColor.rgb*=.70+.60*gr;')};return mat}

const TILE=72,SHEET=288                      // cells
function buildTerrain(){
 const dc=document.createElement('canvas');dc.width=dc.height=256;const dg=dc.getContext('2d');dg.fillStyle='#808080';dg.fillRect(0,0,256,256);for(let i=0;i<5200;i++){const v=rand()<.5?60:200;dg.fillStyle='rgba('+v+','+v+','+v+','+(.1+rand()*.3)+')';const s=1+rand()*3;dg.fillRect(rand()*256,rand()*256,s,s)}
 grainTex=new T.CanvasTexture(dc);grainTex.wrapS=grainTex.wrapT=T.RepeatWrapping;grainTex.anisotropy=8
 // blocks of 12 x 12 cells: full detail where something is built or water runs, coarser elsewhere
 const B=12,bx=Math.ceil((NX-1)/B),by=Math.ceil((NY-1)/B),step=new Uint8Array(bx*by).fill(4)
 const need=(x,y,pad,v)=>{for(let i=Math.floor((x-pad-X0)/STEP/B);i<=Math.floor((x+pad-X0)/STEP/B);i++)for(let j=Math.floor((y-pad-Y0)/STEP/B);j<=Math.floor((y+pad-Y0)/STEP/B);j++)if(i>=0&&j>=0&&i<bx&&j<by&&step[j*bx+i]>v)step[j*bx+i]=v}
 for(let j=0;j<by;j++)for(let i=0;i<bx;i++){const c=[X0+(i+.5)*B*STEP,Y0+(j+.5)*B*STEP];if(inside(c,D.site)||inside(c,D.z3.bnd))step[j*bx+i]=2}
 for(const b of D.buildings)need(...b.c,18,1);for(const s of D.slabs)for(const p of s.r[0])need(...p,6,1);for(const s of D.streams)for(const p of s)need(p[0],p[1],10,1)
 for(const s of D.streets)if(s.t!=='trail')for(let i=1;i<s.p.length;i++){const n=Math.ceil(dist(s.p[i-1],s.p[i])/15);for(let k=0;k<=n;k++)need(...mix(s.p[i-1],s.p[i],k/n),9,1)}
 for(const t of D.z3.trails)for(const p of t.pts)need(p[0]+D.z3.ox,-p[2]+D.z3.oy,10,1);for(const f of D.context)need(...f.c,12,2)
 const H=(i,j)=>HG[clamp(j,0,NY-1)*NX+clamp(i,0,NX-1)]
 for(let sj=0;sj<NY-1;sj+=SHEET)for(let si=0;si<NX-1;si+=SHEET){
  const ei=Math.min(si+SHEET,NX-1),ej=Math.min(sj+SHEET,NY-1),b=[X0+si*STEP,Y0+sj*STEP,X0+ei*STEP,Y0+ej*STEP],tex=paintPlan(b)
  const mat=grained(new T.MeshStandardMaterial({map:tex,roughness:.96,metalness:0,envMapIntensity:.5}),(b[2]-b[0])/8);regions.push({b,plan:tex,rules:null,mat})
  for(let tj=sj;tj<ej;tj+=TILE)for(let ti=si;ti<ei;ti+=TILE){
   const v=[],uv=[],nr=[],idx=[],put=(i,j,drop=0)=>{const x=X0+i*STEP,y=Y0+j*STEP,dx=(H(i+1,j)-H(i-1,j))/(2*STEP),dy=(H(i,j+1)-H(i,j-1))/(2*STEP),l=Math.hypot(dx,dy,1);v.push(x-CX,H(i,j)-ZB-drop,CY-y);uv.push((x-b[0])/(b[2]-b[0]),(y-b[1])/(b[3]-b[1]));nr.push(-dx/l,1/l,dy/l);return v.length/3-1}
   for(let cj=tj;cj<Math.min(tj+TILE,ej);cj+=B)for(let ci=ti;ci<Math.min(ti+TILE,ei);ci+=B){
    const k=step[Math.floor(cj/B)*bx+Math.floor(ci/B)],xe=Math.min(ci+B,ei),ye=Math.min(cj+B,ej),is=[],js=[];for(let i=ci;i<xe;i+=k)is.push(i);is.push(xe);for(let j=cj;j<ye;j+=k)js.push(j);js.push(ye)
    const g=js.map(j=>is.map(i=>put(i,j)))
    for(let a=0;a<js.length-1;a++)for(let c=0;c<is.length-1;c++)idx.push(g[a][c],g[a][c+1],g[a+1][c],g[a][c+1],g[a+1][c+1],g[a+1][c])
    // skirts close the gaps between blocks of different detail
    const skirt=(p,q)=>{for(let n=1;n<p.length;n++){const a=put(...p[n-1],2.5),c=put(...p[n],2.5);idx.push(q[n-1],a,q[n],a,c,q[n],q[n-1],q[n],a,a,q[n],c)}}
    if(k>1){skirt(is.map(i=>[i,cj]),g[0]);skirt(is.map(i=>[i,ye]),g[g.length-1]);skirt(js.map(j=>[ci,j]),g.map(r=>r[0]));skirt(js.map(j=>[xe,j]),g.map(r=>r[r.length-1]))}
   }
   const m=new T.BufferGeometry();m.setIndex(idx);m.setAttribute('position',new T.Float32BufferAttribute(v,3));m.setAttribute('normal',new T.Float32BufferAttribute(nr,3));m.setAttribute('uv',new T.Float32BufferAttribute(uv,2))
   const o=new T.Mesh(m,mat);o.receiveShadow=true;scene.add(o)
  }
 }
 // cut edge of the model, like a laser-cut contour base
 const e=[],edge=(a,b)=>{const za=ground(...a)-ZB,zb=ground(...b)-ZB,A=W(a[0],a[1],ZB),B=W(b[0],b[1],ZB);e.push(A.x,za,A.z,A.x,-30,A.z,B.x,zb,B.z,B.x,zb,B.z,A.x,-30,A.z,B.x,-30,B.z)}
 const xe=X0+(NX-1)*STEP,ye=Y0+(NY-1)*STEP
 for(let x=X0;x<xe;x+=STEP){edge([x,Y0],[Math.min(x+STEP,xe),Y0]);edge([Math.min(x+STEP,xe),ye],[x,ye])}
 for(let y=Y0;y<ye;y+=STEP){edge([xe,y],[xe,Math.min(y+STEP,ye)]);edge([X0,Math.min(y+STEP,ye)],[X0,y])}
 const eg=new T.BufferGeometry();eg.setAttribute('position',new T.Float32BufferAttribute(e,3));eg.computeVertexNormals()
 scene.add(new T.Mesh(eg,new T.MeshStandardMaterial({color:'#b9a57c',roughness:1,side:T.DoubleSide})))
}
function groundSheets(rules){if(rules_===rules)return;rules_=rules;for(const r of regions){if(rules&&!r.rules)r.rules=paintRules(r.b);r.mat.map=rules?r.rules:r.plan}}

// a line laid on the ground
function drape(lines,color,width,lift,name){
 const v=[]
 for(const p of lines)for(let i=1;i<p.length;i++){
  const a=p[i-1],b=p[i],l=dist(a,b),n=Math.max(1,Math.ceil(l/3)),nx=-(b[1]-a[1])/(l||1)*width/2,ny=(b[0]-a[0])/(l||1)*width/2
  for(let k=0;k<n;k++){
   const s=mix(a,b,k/n),e=mix(a,b,(k+1)/n),q=[[s[0]+nx,s[1]+ny],[s[0]-nx,s[1]-ny],[e[0]-nx,e[1]-ny],[e[0]+nx,e[1]+ny]].map(c=>W(c[0],c[1],(name==='pick'||name==='mesh'?surf(...c):ground(...c))+lift))
   for(const c of [q[0],q[1],q[2],q[2],q[3],q[0]])v.push(c.x,c.y,c.z)
  }
 }
 const g=new T.BufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute(v,3))
 const m=new T.Mesh(g,new T.MeshBasicMaterial({color,side:T.DoubleSide,transparent:true,opacity:.92,depthWrite:false,polygonOffset:true,polygonOffsetFactor:-4,polygonOffsetUnits:-4}));m.renderOrder=3;group(name).add(m)
}
