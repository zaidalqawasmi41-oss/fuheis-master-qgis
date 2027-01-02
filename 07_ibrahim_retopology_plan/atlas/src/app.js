// Views, guide, walk, picking and controls.
const icons={rain:'M7 15a4.5 4.5 0 0 1 .4-9A5.5 5.5 0 0 1 18 8a3.6 3.6 0 0 1-.6 7M8 18l-1 3M12.5 17l-1 4M17 18l-1 3',cube:'M12 2 2.8 7.3V17L12 22l9.2-5V7.3ZM3 7.5l9 5 9-5M12 12.5V22',plan:'M3 3h18v18H3zM3 14h8V3M11 10h10M16 10v11',grade:'M2 18h20M3 15 10 5l4 7 3-4 5 7M5 12h9',layers:'M2 7l10-5 10 5-10 5zM2 12l10 5 10-5M2 17l10 5 10-5',info:'M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0M12 11v6M12 7h.01',x:'M6 6l12 12M18 6 6 18',plus:'M5 12h14M12 5v14',minus:'M5 12h14',reset:'M12 2v4M12 18v4M2 12h4M18 12h4M20 12a8 8 0 1 1-16 0 8 8 0 0 1 16 0',rotate:'M4 8a9 9 0 1 1 0 8M4 3v6h6',tilt:'M2 18h20L17 7H7zM12 11V2M9 5l3-3 3 3',next:'m9 5 7 7-7 7',prev:'m15 5-7 7 7 7',chev:'m6 9 6 6 6-6',play:'M6 4v16l13-8z',pause:'M7 5v14M17 5v14',pin:'M20 10c0 5-8 12-8 12S4 15 4 10a8 8 0 1 1 16 0M15 10a3 3 0 1 1-6 0 3 3 0 0 1 6 0',book:'M3 4h7l2 2 2-2h7v15h-7l-2 2-2-2H3zM12 6v15',sun:'M17 12a5 5 0 1 1-10 0 5 5 0 0 1 10 0M12 2v2M12 20v2M2 12h2M20 12h2M5 5l1.6 1.6M17.4 17.4 19 19M5 19l1.6-1.6M17.4 6.6 19 5',road:'M9 3 4 21M15 3l5 18M12 4v3M12 11v3M12 18v3',tree:'M12 21v-6M6 16C0 16 1 8 6 8 6 0 18 0 18 8c5 0 6 8 0 8z',walk:'M13 5a1.5 1.5 0 1 1 .01 0M5 12l4-4 4-1 2 4 5 1M12 8l-2 6 5 3 1 5M10 14l-1 4-4 3',water:'M3 8q2-3 5 0t5 0 5 0 4 0M3 14q2-3 5 0t5 0 5 0 4 0',mesh:'M3 5q9 4 18 0M3 12q9 4 18 0M3 19q9 4 18 0M5 3q4 9 0 18M12 4q3 8 0 17M19 3q-3 9 0 18',house:'M3 11 12 4l9 7M5 10v10h14V10M10 20v-6h4v6',wall:'M3 6h18v5H3zM3 11h18v5H3zM9 6v5M15 11v5'}
const icon=(k,n=19)=>'<svg aria-hidden="true" width="'+n+'" height="'+n+'" viewBox="0 0 24 24" fill="'+(k==='play'?'currentColor':'none')+'" stroke="currentColor" stroke-width="'+(k==='pause'?3.5:1.75)+'" stroke-linecap="round" stroke-linejoin="round"><path d="'+icons[k]+'"/></svg>'
const esc=s=>String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]))
const num=n=>Number(n).toLocaleString('en-US'),km=n=>(n/1000).toFixed(1)+' km'
const S_=D.stats,calm=matchMedia('(prefers-reduced-motion:reduce)').matches
let mode='model',stop_=0,dirty=true,controls,flight=null,auto=false,autoTimer,selected=null,shadowAt=null,paused=calm,hour=0,walk=null,toastTimer,frames=0
const VIA=D.via.map(v=>({...v,l:dist(v.f[0],v.f[v.f.length-1])}))
let userRain=false,raining=false
const shown={buildings:true,trees:true,mesh:false,walls:true,details:true,context:true,zone3:true}

const P=n=>{const p=D.places.find(q=>q.n.startsWith(n))||D.public.find(q=>q.n.startsWith(n));return p?[p.x??p.c[0],p.y??p.c[1]]:[CX,CY]}
// the grove yard and the cabin group with the most houses around them
const densest=(kind,use,r)=>{const b=D.buildings.filter(b=>b.u===use);let m=-1,o=[CX,CY];for(const p of D.places)if(p.k===kind){const n=b.filter(q=>dist(q.c,[p.x,p.y])<r).length;if(n>m){m=n;o=[p.x,p.y]}}return o}
const GROVE=densest('commons','grove_house',60),CABINS=densest('lodge','forest_cabin',55)
// name, arabic, tag, text, facts, target, heading the camera looks towards (degrees from north), tilt from the horizon, distance, layers
const Z=c=>[c[0]+D.z3.ox,-c[2]+D.z3.oy],Z3S=n=>Z(D.z3.stations.find(q=>q.num===n).c)
const stops=[
 {n:'One hillside, one mesh',s:'Overview',ar:'الفحيص',tag:'Zones 01, 02 and 03',d:'Two stone haras hold the gentle ground. Small houses and cabins stand between the olives and oaks around them, and the trails run on into the Zone 03 eco-park.',f:[[num(S_.all),'new buildings'],[num(S_.trees),'trees in Zones 01 and 02']],t:[900,520],h:22,e:40,r:2450},
 {n:'The mesh is the plan',s:'Retopology',ar:'الشبكة',tag:'Urban retopology',d:'Orange lines are the modelled cage: streets and stairs. White lines come from its subdivision: lanes, plot lines and field walls. The main street is one edge loop, bent until a car can climb it at 12 % or less.',f:[['12 %','steepest new street'],[D.mesh.filter(m=>m.c).length,'cage edges']],t:[1130,560],h:8,e:58,r:950,on:{mesh:true}},
 {n:'A street to stay in',s:'Main street',ar:'الشارع الرئيسي',tag:'Upper hara',d:'Granite setts slow the cars, wide limestone pavements run behind bollards, and the ground floors are shops under timber canopies, with tables and crates outside.',f:[[S_.mixed,'shop houses'],['6 m','carriageway']],t:[1150,566],cam:[1112,562,3.4],z:2.2},
 {n:'Stone lanes',s:'Stone lanes',ar:'الأزقة',tag:'Hill hara',d:'Cobbled lanes pass under rooms carried on arches. Doors have stone steps and arched heads, windows have iron grilles, and bougainvillea climbs the corners. Old olives stand in round stone rings with a seat wall.',f:[['arched','passages over the lanes'],['olives','in seat-wall planters']],t:[1019,471],cam:[1004, 464.8, 4.6],z:2.8},
 {n:'The promenade over the valley',s:'Valley promenade',ar:'ممشى الوادي المعلق',tag:'Main street edge',d:'Where the hill falls away below the main street, the pavement carries on over slender columns, with a railing or a low stone parapet, trees in square pits, benches facing the view and warm lamps.',f:[[Math.round(D.prom.reduce((n,r)=>n+2*r.length,0))+' m','of promenade'],[D.prom.length,'stretches']],t:[1224,602],cam:[1195,625,6],z:0},
 {n:'Evening on the main street',s:'Dusk',ar:'المساء',tag:'Upper hara',d:'Shop windows, wall lanterns and street lamps light the walk home, so the street stays in use after the shops close.',f:[[S_.mixed,'lit shop fronts'],['warm','low lamps']],t:[1132,564],cam:[1176,569,5],z:2,sun:3,nopin:1},
 {n:'Souq square',s:'Souq square',ar:'ساحة السوق',tag:'Upper hara',d:'A paved square in level terraces, just off the ridge road. Shops open onto it under arcades, and rain from the paving fills a cistern below.',f:[[num(D.public.find(p=>p.k==='square').m)+' m²','square'],[S_.mixed,'shop houses in the plan']],t:P('Souq square'),h:335,e:30,r:215},
 {n:'Festival theatre',s:'Festival theatre',ar:'مسرح مهرجان الفحيص',tag:'Upper hara',d:'The natural bowl beside the climbing street becomes an open-air theatre for the Fuheis festival. The community centre stands above it and the school shares its yard.',f:[[num(D.public.find(p=>p.k==='theatre').m)+' m²','theatre ground'],['1','park-once court']],t:P('Fuheis festival theatre'),h:30,e:30,r:210},
 {n:'The hosh',s:'Hosh courtyard',ar:'الحوش',tag:'House group',d:'Where a mesh face is gentle enough, houses ring a shared courtyard with a cistern at its centre. A narrow lane on the mesh line leads in, as in the old quarters of Fuheis.',f:[[S_.courts,'shared courtyards'],['under 33 %','slope of these blocks']],t:P('Hosh 02'),h:20,e:42,r:170},
 {n:'The street on arches',s:'Qanater street',ar:'القناطر',tag:'Head of the wadi',d:'Where the main street crosses the wadi it stands on open arches. One arch is set over the stream, so the water, animals and a footpath pass under the street.',f:[[Math.round(VIA.reduce((n,v)=>n+v.l,0))+' m','streets on open arches'],[VIA.reduce((n,v)=>n+v.f.length-1,0),'open bays']],t:[1243,648],z:-5,h:80,e:10,r:80},
 {n:'When it rains',s:'Rain in the wadi',ar:'حين تمطر',tag:'Water',d:'Stairs and streets shed water into side gutters, and stone spouts at each pier drop it clear of the wall. The stream rises under the arches, and the check dams below hold part of it back.',f:[[S_.dams,'check dams'],[num(S_.bunds),'half-moon bunds']],t:[1247,637],z:-6,h:96,e:7,r:56,rain:true},
 {n:'Hill square',s:'Hill square',ar:'ساحة التل',tag:'Hill hara',d:'The second square sits where the contour street meets the stair streets. Kindergarten, clinic and shops are within a few minutes on foot of every house in the hara.',f:[[num(D.public.find(p=>p.k==='saha').m)+' m²','square'],[km(S_.stairs),'stair streets']],t:P('Hill square'),h:70,e:34,r:220},
 {n:'Stair streets',s:'Daraj',ar:'الدرج',tag:'Hill hara',d:'Level streets follow the contour and stairs climb between them, each flight going one way only, up or down. Houses stand in attached rows, each entered from its own level, so the row below never blocks the view.',f:[['2 above, 2 below','most storeys by the street'],['45 %','no building above this slope']],t:[985,455],h:78,e:23,r:330},
 {n:'Houses between the olives',s:'Grove houses',ar:'بيوت البستان',tag:'In the trees',d:'The groves are lived in, not cleared. One or two small houses stand on the edge of each mesh face, and its middle stays an olive yard with a shared oven and cistern.',f:[[S_.grove,'grove houses'],['4 %','of the grove covered']],t:GROVE,h:20,e:30,r:150},
 {n:'Cabins in the oaks',s:'Forest cabins',ar:'أكواخ الغابة',tag:'In the trees',d:'Six small groups of timber cabins stand on posts at the forest edge. They are reached on foot from one timber room each, and the slope and roots below stay undisturbed.',f:[[S_.cabins,'cabins'],['6','groups']],t:CABINS,h:200,e:24,r:120},
 {n:'Terraces that follow the hill',s:'Contour terraces',ar:'المدرجات',tag:'Worked landscape',d:'Dry-stone walls run along the contours, one every 2.5 metres of fall, unbroken from one mesh face to the next. Olives, almonds, figs, lavender and vines are planted between them.',f:[[km(S_.terraces),'new terrace walls'],[km(S_.repaired),'walls repaired']],t:[1000,660],h:350,e:38,r:390},
 {n:'Olive press and groves',s:'Olive press',ar:'معصرة الزيتون',tag:'Worked landscape',d:'A press and farm shop stand between two groves, with vines and orchards on terrace walls and a dry-stone watchtower, as in the hill villages of the region.',f:[[num(S_.kept),'existing trees kept'],['1','olive press and farm shop']],t:P('Olive press'),h:330,e:27,r:260},
 {n:'The wadi slows down',s:'Wadi walk',ar:'ممشى الوادي',tag:'Worked landscape',d:'Low check dams hold back silt and leave pools. Oaks and pistachios grow on stone half-moons that catch rain where the slope is too steep to build.',f:[[S_.dams,'check dams'],[km(S_.walks),'landscape walks']],t:[1262,1385],h:52,e:24,r:190},
 {n:'East hamlet',s:'East hamlet',ar:'الحارة الشرقية',tag:'Eastern ridge',d:'A few low houses on the crown keep to one storey under the skyline limit. The small park and the gate garden join them to the existing town road.',f:[['1 storey','on the crown'],['851 m','skyline limit']],t:[1600,930],h:330,e:30,r:360},
 {n:'Gateway to Zone 03',s:'Zone 03 gateway',ar:'بوابة المتنزه',tag:'Zone 03 by the Zone 03 team',d:'The olive ring ends at the east gateway of the eco-adventure park: visitor centre, trail information and the start of the ridge walk.',f:[[D.z3.trails.length,'park trails'],[D.z3.kiosks.length,'kiosks']],t:Z3S('01'),h:250,e:27,r:230},
 {n:'Ridge walk and lookouts',s:'Ridge walk',ar:'ممشى القمة',tag:'Zone 03 by the Zone 03 team',d:'The easy trail follows the ridge past the café and the ridge court to the south lookout. Harder trails step down both sides into the valley.',f:[[km(D.z3.trails.reduce((n,t)=>n+t.len,0)),'trails'],[D.z3.lounges.length,'pergola rests']],t:Z3S('03'),h:215,e:28,r:420},
 {n:'Valley park',s:'Valley park',ar:'متنزه الوادي',tag:'Zone 03 by the Zone 03 team',d:'The family loop circles the pond, the play area and the park pavilion at the foot of the hill, where the wadis of all three zones arrive.',f:[[D.z3.facs.length,'park buildings'],[num(D.z3.lounges.reduce((n,l)=>n+l.seats,0)),'seats in the shade']],t:Z3S('08'),h:300,e:28,r:330}
]
// ------------------------------------------------------------ camera
const camPos=s=>{if(s.cam){const t=W(s.t[0],s.t[1],surf(...s.t)+(s.z??2)),p=W(s.cam[0],s.cam[1],surf(s.cam[0],s.cam[1])+s.cam[2]);return [p,t]}const t=W(s.t[0],s.t[1],surf(...s.t)+(s.z??4)),a=s.h*rad,e=s.e*rad,aspect=camera.aspect,r=s.r*(aspect<1?clamp(1.15/aspect,1,2):1);const p=t.clone().add(new T.Vector3(-Math.sin(a)*Math.cos(e)*r,Math.sin(e)*r,Math.cos(a)*Math.cos(e)*r));p.y=Math.max(p.y,ground(p.x+CX,CY-p.z)-ZB+(s.r<130?2.5:s.r<200?12:30));return [p,t]}
function fly(pos,target,ms=1200,done){lift=null;if(calm)ms=0;flight={p0:camera.position.clone(),t0:controls.target.clone(),p1:pos,t1:target,at:performance.now(),ms,done};dirty=true}
function planView(ms){const t=mode==='plan'&&stop_?stops[stop_].t:[760,420],r=(mode==='plan'&&stop_?900:3900)*(camera.aspect<1.1?1.1/camera.aspect*.95:1),w=W(t[0],t[1],ground(...t));fly(w.clone().add(new T.Vector3(0,r,.01)),w,ms)}
function resize(){const w=$('stage').clientWidth,h=$('stage').clientHeight;renderer.setPixelRatio(Math.min(devicePixelRatio||1,small?1.5:1.75));renderer.setSize(w,h,false);camera.aspect=w/h;camera.updateProjectionMatrix();dirty=true}

const SUNS=[['Morning',105,36,'#ffe2b8',3.15,'#e3e6df','#7fa9cf','#fff0cf'],['Midday',165,60,'#fff6e6',3.1,'#dfe8ea','#74a3d0','#ffffff'],['Evening',262,20,'#ffcf9c',2.9,'#f0d9bd','#8fa5c0','#ffcf94'],['Dusk',266,7,'#ff9e66',1.25,'#d99c86','#43557f','#ff9a58']]
let userHour=0
let skyKey=''
function weather(){                          // sky, haze and the gloss of wet ground
 const [,az,el,,,low,top,glow]=SUNS[hour],key=hour+'|'+raining+'|'+mode;if(key===skyKey)return;skyKey=key
 const u=dome.material.uniforms,a=az*rad,e=el*rad;u.top.value.set(raining?'#8d979d':top);u.low.value.set(raining?'#c3c9c8':low);u.glow.value.set(raining?'#c3c9c8':glow);u.cloud.value=raining?1:.5;u.sunDir.value.set(Math.sin(a)*Math.cos(e),Math.sin(e),-Math.cos(a)*Math.cos(e))
 dome.visible=mode==='model';const dusk=hour===3&&mode==='model'   // windows, lamps and signs come on
 litMat.emissiveIntensity=dusk?.85:0;lampMat.emissiveIntensity=dusk?1.9:0;signMat.emissiveIntensity=dusk?.5:0;if(glowPoints)glowPoints.visible=dusk;scene.background=new T.Color(mode==='model'?low:'#eceade');scene.fog.color.set(mode==='model'?raining?'#c3c9c8':low:'#eceade');environment();scene.environmentIntensity=raining?.62:dusk?.34:.42
 sky.intensity=mode==='rules'?1.7:raining?1.35:dusk?.52:.72;for(const r of regions){r.mat.color.set(raining?'#c9c4b8':'#ffffff');r.mat.roughness=raining?.72:.96}
 for(const m of roadMats){m.roughness=raining?.30:.86;m.color.set(raining?'#a9a9a8':'#ffffff')}stoneMat.color.set(raining?'#dcd8d0':'#ffffff')
 waterMat.color.set(raining?'#5f6450':'#517f80');waterMat.opacity=raining?.94:.84;waterMat.roughness=raining?.62:.13;waterMat.envMapIntensity=raining?.4:1.1;waterMat.normalScale.setScalar(raining?.2:.28);foamMat.opacity=raining?.42:.5;haze()
}
function haze(){const f=scene.fog;if(mode!=='model'){f.near=9e4;f.far=1e5}else if(raining){f.near=walk?60:500;f.far=walk?900:4200}else{f.near=walk?400:2600;f.far=walk?2600:9000}}
function setRain(on){if(raining===on)return;raining=on;weather();shadowAt=null;applyLayers();dock()}
function light(force){
 const d=camera.position.distanceTo(controls.target),size=clamp(d*.48,60,1500),t=controls.target,last=shadowAt
 if(!force&&last&&last.t.distanceTo(t)<size*.16&&Math.abs(last.size/size-1)<.22)return
 weather();const [,az,el,c,i]=mode==='model'?SUNS[hour]:['',315,52,'#ffffff',mode==='rules'?1.7:2.6],a=az*rad,e=el*rad,dir=new T.Vector3(Math.sin(a)*Math.cos(e),Math.sin(e),-Math.cos(a)*Math.cos(e))
 sun.color.set(raining?'#dbe4ea':c);sun.intensity=raining?1.15:i
 sun.target.position.copy(t);sun.position.copy(t).addScaledVector(dir,1600);const s=sun.shadow.camera;s.left=s.bottom=-size;s.right=s.top=size;s.near=100;s.far=3600;s.updateProjectionMatrix()
 sun.shadow.normalBias=clamp(size/900,.06,.8);renderer.shadowMap.needsUpdate=true;shadowAt={t:t.clone(),size}
}

// ------------------------------------------------------------ what is visible
function applyLayers(){
 const on=stops[stop_].on&&mode==='model'?{...shown,...stops[stop_].on}:shown,g=(k,v)=>{if(groups[k])groups[k].visible=v}
 const rules=mode==='rules',wet=mode==='model'&&(userRain||!!stops[stop_].rain);if(wet!==raining){setRain(wet);return}
 g('buildings',on.buildings&&!rules);g('tiers',on.buildings&&rules);g('trees',on.trees&&!rules);g('kept',on.trees&&!rules);g('walls',on.walls&&!rules);g('details',on.details&&!rules)
 g('ground',!rules||true);g('context',on.context);g('zone3',on.zone3);g('z3trees',on.zone3&&on.trees&&!rules);g('water',!rules);g('flood',raining);g('mesh',on.mesh||mode==='plan'&&shown.mesh);g('pick',true)
 groundSheets(rules)
 renderer.shadowMap.needsUpdate=true;dirty=true;legend()
}
function legend(){
 const items=mode==='rules'?[...Object.values(TIER),[SLOPES[1],'Slope under 15 %'],[SLOPES[2],'15 to 28 %'],[SLOPES[3],'28 to 45 %'],[SLOPES[4],'Over 45 %: no building'],['#6f8f58','Tree land: small houses only'],['#5f9aa0','Wadi: no building']]
  :[['#f2ece0','Houses and shops'],['#e2d3ad','Squares and courtyards'],['#7d7f80','Car streets'],['#e9dfc6','Stairs and lanes'],['#7f9166','Olive groves kept'],['#4d7340','New oaks and pistachios'],['#3f8fa3','Wadi stream and pools'],['#5a3d99','Zone 03 and trail kit'],...(shown.mesh||stops[stop_].on?.mesh&&mode==='model'?[['#e2602c','Mesh cage edge'],['#ffffff','Subdivision edge']]:[])]
 $('legend').innerHTML=items.map(([c,t])=>'<div><em class="sw" style="--sw:'+c+'"></em>'+t+'</div>').join('')
}

// ------------------------------------------------------------ panels
const USE={residential:'House',mixed_use:'Homes over shops',public_facility:'Public building',grove_house:'House between the olives',forest_cabin:'Forest cabin'}
const WAY={main:['Main street','Two lanes with wide pavements and trees'],local:['Local street','Slow shared street for residents and the shuttle'],existing:['Existing street','Mapped in OpenStreetMap, kept'],stair:['Daraj','Public stair street with landings and a handrail'],walk:['Lane','Level walking lane on a mesh line'],trail:['Landscape walk','Gravel path on a mesh line'],steps:['Landscape steps','Stepped part of a landscape walk'],farm:['Farm lane','Single lane to the olive press']}
const FIELD={olive_kept:['Olive grove','Mapped tree land. The trees stay. At most two small houses stand on the edge of each mesh face, reached by a narrow lane, and no car street enters.'],riparian:['Wadi corridor','Check dams, pools and streamside trees. Kept clear of buildings.'],oak_slope:['Oak and pistachio slope','Stone half-moons collect rain for native trees on ground too steep to build.'],orchard:['Terrace orchard','Almond, fig and carob on repaired dry-stone terraces.'],vines:['Vineyard terrace','Vines on low terraces near the press.'],gardens:['Food gardens','Shared plots for the houses next to them.']}
function story(){
 const s=stops[stop_],b=selected;let tag=s.tag,title=s.n,ar=s.ar,desc=s.d,facts=s.f,rows=[]
 if(!b&&mode==='plan'&&!stop_){tag='Site plan';title='Every line has a job';ar='المخطط';desc='Streets, stairs, plot lines and field walls all lie on the same mesh. Switch on the mesh in Layers to compare, or select any house, street or field.'}
 if(!b&&mode==='rules'){tag='Slope and height rules';title='Build on the gentle ground';ar='الميل والارتفاع';desc='Each house takes its height from the slope under it. Ground over 45 % and the wadis carry no buildings. In tree land only small houses stand between the trunks.';facts=[[S_.tiers.H3+S_.tiers.H4,'stepped houses'],['0 m²','on steep ground or wadi']]}
 if(b){facts=null;ar='';tag=b.tag;title=b.title;desc=b.desc;rows=b.rows;ar=b.ar||''}
 $('story').innerHTML='<button class="x" id="hide" aria-label="Hide guide">'+icon('x')+'</button><div class="eyebrow">'+esc(tag)+'</div><h1>'+esc(title)+'</h1>'+(ar?'<div class="ar" lang="ar" dir="rtl">'+esc(ar)+'</div>':'')+'<p>'+esc(desc)+'</p>'
  +(facts?'<div class="facts">'+facts.map(([k,t])=>'<div><b>'+esc(k)+'</b><span>'+esc(t)+'</span></div>').join('')+'</div>':'')+(rows.length?'<div class="detail">'+rows.map(([k,t])=>'<div><span>'+esc(k)+'</span><b>'+esc(t)+'</b></div>').join('')+'</div>':'')
  +(b?'<button class="subtle" id="back">'+icon('prev',16)+'Back to guide</button>':mode==='model'&&!stop_?'<button class="primary" id="startWalk">'+icon('walk')+'Walk from square to square</button>':'')
 $('story').scrollTop=0;$('hide').onclick=()=>fold(true)
 if($('back'))$('back').onclick=()=>{select(null)}
 if($('startWalk'))$('startWalk').onclick=startWalk
}
const fold=h=>{$('story').hidden=h;$('expand').hidden=!h||!!walk}
function toast(s,ms=2800){$('toast').textContent=s;$('toast').hidden=false;clearTimeout(toastTimer);toastTimer=setTimeout(()=>$('toast').hidden=true,ms)}
function dock(){
 $('places').innerHTML=icon('pin',17)+'<span>'+esc(stops[stop_].s)+'</span>'+icon('chev',15);$('go').innerHTML=icon(auto?'pause':'play',15)+(auto?'Stop tour':'Start tour')
 $('motion').innerHTML=icon(paused?'play':'pause',15)+(paused?'Play':'Pause');$('sun').innerHTML=icon('sun',18)+SUNS[hour][0];$('rain').innerHTML=icon('rain',18)+'Rain';$('rain').setAttribute('aria-pressed',raining)
 all('#locations button').forEach((e,i)=>e.classList.toggle('current',i===stop_))
}
function stopTour(){clearTimeout(autoTimer);auto=false}
function visit(i,guided){
 if(!guided)stopTour();endWalk();if(mode!=='model')setMode('model',true)
 stop_=(i+stops.length)%stops.length;selected=null;hour=stops[stop_].sun??userHour;outline();story();fold(small);dock();hidePanels();applyLayers();const [p,t]=camPos(stops[stop_]);fly(p,t,guided?2200:1300);light(true)
 if(guided)autoTimer=setTimeout(()=>{if(stop_===stops.length-1){stopTour();dock()}else visit(stop_+1,true)},9500)
}
function setMode(m,quiet){
 endWalk();stopTour();mode=m;selected=null;outline();document.body.dataset.mode=m;all('nav [data-mode]').forEach(b=>b.setAttribute('aria-pressed',b.dataset.mode===m))
 const top=m!=='model';controls.enableRotate=!top;controls.maxPolarAngle=top?.0001:1.46;controls.minDistance=top?120:30;controls.touches={ONE:T.TOUCH.PAN,TWO:top?T.TOUCH.DOLLY_PAN:T.TOUCH.DOLLY_ROTATE};$('orbit').hidden=top
 if(m!=='model'&&!quiet)stop_=0
 applyLayers();story();fold(small);dock();hidePanels();shadowAt=null
 if(quiet)return
 if(top)planView(1100);else{const [p,t]=camPos(stops[stop_]);controls.maxPolarAngle=1.46;fly(p,t,1100)}
}
function hidePanels(){$('layers').hidden=true;$('layerBtn').setAttribute('aria-expanded',false);$('locations').hidden=true;$('places').setAttribute('aria-expanded',false)}

// ------------------------------------------------------------ select by ray against ground and houses
const bins=new Map(),BIN=40
for(const f of D.context){f.old=1;f.box=boxOf(f.r);f.top=Math.max(...f.r.map(p=>ground(...p)))+(f.n||2)*3}
for(const b of [...D.buildings,...D.context])for(let i=Math.floor(b.box[0]/BIN);i<=Math.floor(b.box[2]/BIN);i++)for(let j=Math.floor(b.box[1]/BIN);j<=Math.floor(b.box[3]/BIN);j++){const k=i+','+j;if(!bins.has(k))bins.set(k,[]);bins.get(k).push(b)}
function hit(px,py){
 const r=$('web').getBoundingClientRect(),v=new T.Vector3((px-r.left)/r.width*2-1,1-(py-r.top)/r.height*2,.5).unproject(camera),d=v.sub(camera.position).normalize(),o=camera.position
 for(let s=1,step=1.5;s<9000;s+=step){
  const x=o.x+d.x*s+CX,y=CY-(o.z+d.z*s),z=o.y+d.y*s+ZB;if(x<X0||y<Y0||x>X1||y>Y1){step=8;if(s>8500)return null;continue}
  const g=ground(x,y),k=deckAt(x,y),gap=k!==null&&z>k-1?z-k:z-g;if(gap<24)for(const b of bins.get(Math.floor(x/BIN)+','+Math.floor(y/BIN))||[])if(shown[b.old?'context':'buildings']&&z<b.top+.9&&inside([x,y],b.r))return {x,y,b}
  if(gap<=0)return {x,y};step=clamp(gap*.25,.6,40)
 }
 return null
}
function describe(h){
 if(!h)return null;const p=[h.x,h.y],b=h.b
 if(b&&b.old)return {ring:b.r,tag:'Existing',title:'Existing building',ar:'بناء قائم',desc:'Already there. Outline from '+(b.near?'satellite imagery or OpenStreetMap':'OpenStreetMap')+', height estimated. The plan builds around it.',rows:[['Storeys drawn',b.n||'2 to 3 (estimate)']]}
 if(!b&&shown.zone3){const q=Z3.items.find(q=>dist(q.p,p)<q.r);if(q)return {ring:Array.from({length:20},(_,i)=>at(q.p,i*tau/20,q.r,0)),...q};const t=Z3.trails.find(t=>nearest(p,t.p)<2.6);if(t)return {line:t.p,tag:t.i,title:t.n,ar:t.ar,desc:'Trail of the eco-adventure park, by the Zone 03 team. Steep parts become stone steps.',rows:[['Length',num(Math.round(t.l))+' m'],['Level',t.d]]}}
 const pl=!b&&D.places.find(q=>(q.k==='commons'||q.k==='lodge')&&dist([q.x,q.y],p)<(q.k==='lodge'?6.5:5.5));if(pl)return {ring:Array.from({length:20},(_,i)=>at([pl.x,pl.y],i*tau/20,6,0)),tag:pl.k==='lodge'?'Cabin group':'Shared yard',title:pl.n,ar:pl.ar,desc:pl.note+'.',rows:[]}
 if(b){const civic=b.u==='public_facility',pb=civic&&D.public.slice().sort((a,c)=>dist(a.c,b.c)-dist(c.c,b.c))[0]
  return {ring:b.r,tag:b.id+(b.p?'  /  '+b.p:''),title:civic?pb.n:USE[b.u],ar:civic?pb.ar:'',desc:b.u==='grove_house'?'A small stone house with a timber veranda and a planted roof, set where a gap between mapped trees allows it.':b.u==='forest_cabin'?'One timber room on posts. The ground, roots and rainwater below it are left alone.':b.b?'Entered from the street level. The lower '+(b.b>1?b.b+' storeys open':'storey opens')+' to the valley side only, so the house steps with the hill.':'Entered from the street level, with all storeys above it.',
   rows:[['Storeys above street',b.a],['Storeys below street',b.b],['Height',b.h+' m'],['Footprint',num(b.m)+' m²'],...(b.cr?[]:[]),...(b.pm?[['Plot',num(b.pm)+' m²']]:[]),['Ground slope',b.s+' %'],['Height tier',b.t],['Skyline limit',b.cr+' m']]}}
 const s=D.streets.filter(s=>nearest(p,s.p)<Math.max(2,s.w/2)).sort((a,c)=>nearest(p,a.p)-nearest(p,c.p))[0]
 if(s&&(mode!=='rules'||s.c))return {line:s.p,tag:s.i,title:WAY[s.t][0]===s.n||!s.n?WAY[s.t][0]:s.n,desc:(s.n==='Realigned street'?'A mapped street, redrawn here along a loop of the mesh so that it runs with the hill':WAY[s.t][1])+'.',rows:[['Length',Math.round(s.l)+' m'],['Width',s.w+' m'],...(s.c?[['Carriageway',s.c+' m']]:[]),[s.t==='existing'?'Steepest part (terrain model)':'Steepest part',Math.round(s.g*10)/10+' %']]}
 const c=D.courts.find(c=>inside(p,c.r));if(c)return {ring:c.r,tag:c.i,title:'Shared hosh',ar:'الحوش',desc:'A courtyard shared by the houses around it, stepped with the slope, with a cistern and shade trees.',rows:[['Area',num(c.m)+' m²']]}
 const u=D.public.find(c=>inside(p,c.r));if(u)return {ring:u.r,tag:u.i,title:u.n,ar:u.ar,desc:'Public ground on the mesh, open to both haras.',rows:[['Area',num(u.m)+' m²']]}
 const l=D.plots.find(c=>inside(p,c.r));if(l)return {ring:l.r,tag:l.i,title:'House plot',desc:'One strip of a mesh face, with its garden behind a low stone wall.',rows:[['Use',USE[l.u]]]}
 const f=D.fields.find(c=>inside(p,c.r[0]));if(f)return {ring:f.r[0],tag:f.q,title:FIELD[f.k][0],desc:FIELD[f.k][1],rows:[['Area',num(f.m)+' m²'],['Mean slope',Math.round(f.s)+' %']]}
 return null
}
let mark=null
function outline(){if(mark){group('pick').remove(mark);mark.geometry.dispose();mark=null}
 if(selected){const n=group('pick').children.length;drape([selected.ring?[...selected.ring,selected.ring[0]]:selected.line],'#e2602c',mode==='model'?1.1:2.4,.5,'pick');mark=group('pick').children[n];mark.material.depthTest=false;mark.renderOrder=9}dirty=true}
function select(d){selected=d;outline();story();if(d||!small)fold(false);hidePanels()}

// ------------------------------------------------------------ labels
const pins=[]
function labels(){stops.forEach((s,i)=>{if(i<2||s.nopin)return;const e=document.createElement('button');e.className='pin';e.textContent=s.s;e.onclick=()=>visit(i);$('labels').append(e);pins.push({e,i,p:W(s.t[0],s.t[1],ground(...s.t)+15)})})}
function placeLabels(){
 const w=$('stage').clientWidth,h=$('stage').clientHeight,far=camera.position.distanceTo(controls.target),used=[]
 for(const q of pins.slice().sort((a,b)=>(b.i===stop_)-(a.i===stop_))){const v=q.p.clone().project(camera),x=(v.x+1)/2*w,y=(1-v.y)/2*h;let ok=!walk&&v.z<1&&x>30&&x<w-30&&y>56&&y<h-50&&(q.i===stop_?far>300:far>420||mode!=='model')
  const ew=q.e.textContent.length*7.4+28;if(x-ew/2<4||x+ew/2>w-4||x+ew/2>w-64&&y<310)ok=false
  if(ok){if(used.some(u=>Math.abs(u[0]-x)<(u[2]+ew)/2+4&&Math.abs(u[1]-y)<38))ok=false;else used.push([x,y,ew])}
  q.e.hidden=!ok;if(ok){q.e.classList.toggle('active',q.i===stop_);q.e.style.transform='translate('+Math.round(x)+'px,'+Math.round(y-40)+'px) translate(-50%,-50%)'}}
}
function scaleBar(){const t=controls.target,a=t.clone().project(camera),r=new T.Vector3(1,0,0).applyQuaternion(camera.quaternion),b=t.clone().addScaledVector(r,100).project(camera),px=Math.abs(b.x-a.x)/2*$('stage').clientWidth;let m=[1000,500,200,100,50,20,10].find(m=>m/100*px<170)||10;$('scale').querySelector('span').textContent=m+' m';$('scale').querySelector('b').style.width=Math.round(m/100*px)+'px'}

// ------------------------------------------------------------ walk, after the station walk of the Zone 03 page
const WK=(()=>{const p=D.route.p,s=[0];for(let i=1;i<p.length;i++)s.push(s[i-1]+dist(p[i-1],p[i]));const L=s[s.length-1]
 const pos=u=>{u=clamp(u,0,L);let i=1;while(i<p.length-1&&s[i]<u)i++;return mix(p[i-1],p[i],clamp((u-s[i-1])/(s[i]-s[i-1]||1),0,1))}
 return {L,pos,stations:[['Souq square','ساحة السوق',P('Souq square')],['Festival theatre','مسرح المهرجان',P('Fuheis festival theatre')],['Hosh 01','الحوش',P('Hosh 01')],['Street on arches','القناطر',[1250,637]],['Hill square','ساحة التل',P('Hill square')],['Hill lookout','مطل التل',P('Hill belvedere')]].map(([n,ar,q])=>{let b=0,m=1e9;for(let u=0;u<=L;u+=4){const d=dist(pos(u),q);if(d<m){m=d;b=u}}return {n,ar,u:b}})}})()
function startWalk(){if(mode!=='model')setMode('model',true);stopTour();hidePanels();selected=null;outline();stop_=0;applyLayers();flight=null;walk={u:0,on:!calm,v:1};document.body.classList.add('walking');$('walkbar').hidden=false;fold(true);$('expand').hidden=true;controls.enabled=false;camera.fov=62;camera.near=.3;camera.updateProjectionMatrix();haze();stepWalk(0,true);dock()}
function endWalk(){if(!walk)return;walk=null;lift=null;document.body.classList.remove('walking');$('walkbar').hidden=true;controls.enabled=true;camera.fov=30;camera.near=1;camera.updateProjectionMatrix();haze();shadowAt=null;const [p,t]=camPos(stops[stop_]);camera.position.copy(p);controls.target.copy(t);fold(small);story();dirty=true}
function stepWalk(dt,jump){
 if(walk.on)walk.u=Math.min(WK.L,walk.u+dt*6.5*walk.v);if(walk.u>=WK.L)walk.on=false
 const a=WK.pos(walk.u),q=WK.pos(walk.u+13),eye=W(a[0],a[1],surf(...a)+2.4),look=W(q[0],q[1],surf(...q)+2);if(dist(a,q)<2){const r=WK.pos(walk.u-10);look.copy(W(2*a[0]-r[0],2*a[1]-r[1],surf(...a)+2))}
 const k=jump?1:1-Math.exp(-dt*2.6);camera.position.lerp(eye,k);controls.target.lerp(look,k);camera.lookAt(controls.target)
 const st=WK.stations.reduce((b,s)=>Math.abs(s.u-walk.u)<Math.abs(b.u-walk.u)?s:b);$('wname').innerHTML='<b>'+st.n+'</b><span lang="ar" dir="rtl">'+st.ar+'</span><small>'+Math.round(walk.u)+' of '+Math.round(WK.L)+' m, ground at '+Math.round(surf(...a))+' m</small>'
 $('wslide').value=walk.u/WK.L*1000;$('wplay').innerHTML=icon(walk.on?'pause':'play',16);$('wplay').setAttribute('aria-label',walk.on?'Pause walk':'Continue walk');dirty=true
}
const station=d=>{const i=WK.stations.reduce((b,s,i)=>Math.abs(s.u-walk.u)<Math.abs(WK.stations[b].u-walk.u)?i:b,0);walk.u=WK.stations[clamp(i+d,0,WK.stations.length-1)].u;stepWalk(0,true)}

// ------------------------------------------------------------ free roaming
const held=new Set(),KEYS={KeyW:'f',ArrowUp:'f',KeyS:'b',ArrowDown:'b',KeyA:'l',ArrowLeft:'l',KeyD:'r',ArrowRight:'r',KeyQ:'tl',KeyE:'tr',Equal:'in',NumpadAdd:'in',Minus:'out',NumpadSubtract:'out',ShiftLeft:'fast',ShiftRight:'fast'}
let lift=null                                // height of the view centre over the ground, set once the visitor takes the camera
const level=(x,z)=>surf(x+CX,CY-z)-ZB
function takeOver(){flight=null;if(auto){stopTour();dock()}if(lift===null)lift=clamp(controls.target.y-level(controls.target.x,controls.target.z),2,25);dirty=true}
function roam(dt){
 const t=controls.target,p=camera.position,top=mode!=='model'
 if(held.size){
  const off=p.clone().sub(t),d=off.length(),has=k=>held.has(k)?1:0,ahead=new T.Vector3(-off.x,0,-off.z)
  if(ahead.lengthSq()<1e-6)ahead.set(0,0,-1);ahead.normalize()
  const side=new T.Vector3(-ahead.z,0,ahead.x),move=ahead.multiplyScalar(has('f')-has('b')).addScaledVector(side,has('r')-has('l'))
  if(move.lengthSq())t.addScaledVector(move.normalize(),Math.max(25,d*.7)*dt*(has('fast')?2.5:1))
  if(!top)off.applyAxisAngle(new T.Vector3(0,1,0),(has('tl')-has('tr'))*1.3*dt)
  off.setLength(clamp(d*Math.exp((has('out')-has('in'))*1.4*dt),controls.minDistance,controls.maxDistance));p.copy(t).add(off);dirty=true
 }
 const x=clamp(t.x,X0-CX,X1-CX),z=clamp(t.z,CY-Y1,CY-Y0);p.x+=x-t.x;p.z+=z-t.z;t.x=x;t.z=z          // never lose the site
 if(top)return
 const dy=(level(t.x,t.z)+lift-t.y)*(1-Math.exp(-dt*5));if(Math.abs(dy)>.01){t.y+=dy;p.y+=dy;dirty=true}   // the centre rides on the hill
 const mx=p.x+CX,my=CY-p.z,b=(bins.get(Math.floor(mx/BIN)+','+Math.floor(my/BIN))||[]).find(b=>shown[b.old?'context':'buildings']&&p.y+ZB<b.top+3&&inside([mx,my],b.r))
 if(b){p.y+=(b.top+3-ZB-p.y)*(1-Math.exp(-dt*8));dirty=true}                                             // rise over roofs, not into them
}

// ------------------------------------------------------------ interface
function setup(){
 all('[data-i]').forEach(b=>b.insertAdjacentHTML('afterbegin',icon(b.dataset.i)))
 const L=[['mesh','mesh','Retopology mesh'],['buildings','house','Houses and shops'],['trees','tree','Trees and vines'],['walls','wall','Terraces and bunds'],['details','walk','People and street life'],['context','cube','Existing buildings'],['zone3','road','Zone 03 eco-park']]
 $('layers').innerHTML='<button class="x" aria-label="Close layers">'+icon('x')+'</button><h2>Layers</h2>'+L.map(([k,i,t])=>'<label>'+icon(i)+t+'<input type="checkbox" data-layer="'+k+'"'+(shown[k]?' checked':'')+'></label>').join('')
 $('layers').querySelector('.x').onclick=hidePanels
 all('[data-layer]').forEach(e=>e.onchange=()=>{shown[e.dataset.layer]=e.checked;const s=stops[stop_];if(s.on)s.on={...s.on,[e.dataset.layer]:e.checked};applyLayers()})
 $('layerBtn').onclick=()=>{const o=$('layers').hidden;hidePanels();$('layers').hidden=!o;$('layerBtn').setAttribute('aria-expanded',o)}
 $('locations').innerHTML=stops.map((s,i)=>'<button data-stop="'+i+'">'+esc(s.s)+'</button>').join('');all('[data-stop]').forEach(b=>b.onclick=()=>visit(+b.dataset.stop))
 $('places').onclick=()=>{const o=$('locations').hidden;hidePanels();$('locations').hidden=!o;$('places').setAttribute('aria-expanded',o)}
 $('prev').onclick=()=>visit(stop_-1);$('next').onclick=()=>visit(stop_+1);$('go').onclick=()=>{if(auto){stopTour();dock()}else{auto=true;visit(stop_===stops.length-1?0:stop_,true)}}
 $('motion').onclick=()=>{paused=!paused;dock()};$('rain').onclick=()=>{const on=!raining;userRain=on;if(!on&&stops[stop_].rain)stops[stop_].rain=false;applyLayers();light(true);dock()};$('sun').onclick=()=>{userHour=hour=(hour+1)%SUNS.length;light(true);dock();dirty=true}
 all('nav [data-mode]').forEach(b=>b.onclick=()=>setMode(b.dataset.mode));$('expand').onclick=()=>fold(false)
 const zoom=k=>{const d=camera.position.clone().sub(controls.target),n=clamp(d.length()*k,controls.minDistance,controls.maxDistance);fly(controls.target.clone().add(d.setLength(n)),controls.target.clone(),320)}
 $('zoomIn').onclick=()=>zoom(.66);$('zoomOut').onclick=()=>zoom(1.5);$('home').onclick=()=>{if(mode==='model')visit(0);else{stop_=0;planView(700)}}
 const turn=(a,tilt)=>{const d=camera.position.clone().sub(controls.target),s=new T.Spherical().setFromVector3(d);if(a==='north')s.theta=0;else s.theta+=a;if(tilt)s.phi=s.phi>1.05?.5:s.phi+.3;fly(controls.target.clone().add(new T.Vector3().setFromSpherical(s)),controls.target.clone(),500)}
 $('north').onclick=()=>turn('north');$('rotate').onclick=()=>turn(pi/6);$('tilt').onclick=()=>turn(0,true)
 $('aboutBtn').onclick=()=>$('about').showModal();$('wplay').onclick=()=>{if(walk.u>=WK.L)walk.u=0;walk.on=!walk.on;stepWalk(0)};$('wprev').onclick=()=>station(-1);$('wnext').onclick=()=>station(1);$('wend').onclick=endWalk;$('wslide').oninput=e=>{walk.u=e.target.value/1000*WK.L;stepWalk(0,true)}
 let down=null;const c=$('web');const pinAt=(x,y)=>pins.find(q=>{if(q.e.hidden)return false;const r=q.e.getBoundingClientRect();return x>=r.left&&x<=r.right&&y>=r.top&&y<=r.bottom})
 c.addEventListener('pointerdown',e=>{takeOver();down=e.isPrimary?[e.clientX,e.clientY,performance.now()]:null})    // a second finger is a pinch, not a click
 c.addEventListener('pointermove',e=>{c.style.cursor=!e.buttons&&pinAt(e.clientX,e.clientY)?'pointer':''})
 c.addEventListener('pointerup',e=>{if(!down||walk)return;const q=Math.hypot(e.clientX-down[0],e.clientY-down[1])<6&&performance.now()-down[2]<500&&e.button===0;down=null;if(q){const pin=pinAt(e.clientX,e.clientY);if(pin)return visit(pin.i);const d=describe(hit(e.clientX,e.clientY));if(d)select(d);else toast('Select a house, street or field.')}})
 c.addEventListener('wheel',takeOver,{passive:true})
 addEventListener('keydown',e=>{if(e.target.matches('input,dialog *')||e.ctrlKey||e.metaKey||e.altKey)return;const k=KEYS[e.code];if(k&&!walk){if(k!=='fast'){e.preventDefault();takeOver()}held.add(k);return}if(e.code==='KeyH')$('home').click();else if(e.key==='Escape'){if(walk)endWalk();else hidePanels()}else if(e.code==='PageDown'&&!walk){e.preventDefault();visit(stop_+1)}else if(e.code==='PageUp'&&!walk){e.preventDefault();visit(stop_-1)}else if(e.key===' '&&walk){e.preventDefault();$('wplay').click()}})
 addEventListener('keyup',e=>held.delete(KEYS[e.code]));addEventListener('blur',()=>held.clear())
 new ResizeObserver(resize).observe($('stage'))
}
$('explain').innerHTML='<div class="eyebrow">About</div><h2>Fuheis Retopology Atlas</h2><p>A student plan for the Fuheis hillside in Jordan. A quad mesh modelled over the terrain sets out every street, stair, plot and field of Zones 01 and 02, and the slope decides what each face becomes. Zone 03 is the eco-park of the Zone 03 team, shown from their own model on the same ground.</p><h3>Moving around</h3><p>Drag, or use WASD or the arrow keys, to move. Right-drag, or Q and E, to turn. Scroll, or + and −, to zoom into the middle of the view. Hold Shift to move faster. H shows the whole site, Page Up and Page Down step through the places.</p><h3>How a mesh face gets its use</h3><p>Ground over 45 % and wadi buffers stay open. Gentle faces become courtyard blocks, steeper ones become attached stepped rows. Faces under trees take one or two small houses on their edge and keep a grove yard in the middle. The rest is planted or terraced.</p><h3>Limits</h3><p>Several mapped unmade streets are redrawn along mesh loops; that is a proposal, not what is on the ground today. Terrain comes from a 10 m model; existing trees and some roofs are traced from satellite images. Heights of existing buildings are estimates, and the shrubs around the zones are only drawn for scale. The water levels show the idea and are not a flood calculation. Building between the trees relaxes the team rule that keeps tree land free, and needs a tree survey, fire access and engineering design.</p><h3>Credits</h3><p>Zone 03, with its trails, kiosks, pergolas, bridges, solar field and planting rules, is the work of the Zone 03 team, taken from their <a href="https://zaidalqawasmi41-oss.github.io/fuheis-master-qgis/zone3_3d.html" target="_blank" rel="noopener">3D page</a>. Kiosks, pergolas and the walking tour in Zones 01 and 02 follow the same kit.</p><small>Map data © OpenStreetMap contributors (ODbL). Terrain: Copernicus DEM. Existing trees and compounds traced from satellite imagery. 3D: three.js, MIT licence.</small>'

// ------------------------------------------------------------ run
function frame(now){
 requestAnimationFrame(frame);const dt=Math.min(.1,(now-(frame.t||now))/1000);frame.t=now;if(document.hidden)return
 if(flight){const f=flight,t=f.ms?clamp((now-f.at)/f.ms,0,1):1,k=t*t*(3-2*t);camera.position.lerpVectors(f.p0,f.p1,k);controls.target.lerpVectors(f.t0,f.t1,k);if(t>=1){flight=null;f.done?.()}dirty=true}
 else if(!walk&&lift!==null)roam(dt)
 if(walk)stepWalk(dt);else if(controls.update())dirty=true
 const d=camera.position.distanceTo(controls.target),near=walk||d<620
 if(!paused&&mode==='model'){if(near&&shown.details){moveAll(dt);dirty=true}if(raining||walk||d<800){flow(dt);dirty=true}}
 if(!dirty)return;dirty=false
 if(!walk){const g=ground(camera.position.x+CX,CY-camera.position.z)-ZB+3;if(camera.position.y<g)camera.position.y=g}
 if(treeDetail(walk?150:small?110:clamp(d*1.1,230,420)))shadowAt=null;if(groups.site)groups.site.visible=!walk&&d>420;light();if(glowPoints)glowPoints.material.uniforms.scale.value=renderer.domElement.height/(2*Math.tan(camera.fov*rad/2));renderer.render(scene,camera);placeLabels();scaleBar();$('north').firstElementChild.style.transform='rotate('+(controls.getAzimuthalAngle()/rad)+'deg)';frames++
}
const wait=()=>new Promise(r=>setTimeout(r,0))
async function boot(){
 try{makeScene()}catch(e){$('loading').innerHTML='<b>Fuheis</b><span>This page needs WebGL. Turn on hardware acceleration or try another browser.</span>';return}
 const say=s=>{$('loading').querySelector('span').textContent=s;return wait()}
 makeMaterials();detailMaterials();await say('Shaping the terrain…');buildTerrain();await wait();streets()
 await say('Building houses from the mesh…');architecture();await wait();viaducts();promenade()
 await say('Laying stairs and terraces…');ways();fieldWorks();water()
 await say('Opening the trails of Zone 03…');zone3(T);sabats();planters()
 await say('Planting groves…');trees();places();traffic();lights();tierVolumes()
 drape(D.mesh.filter(m=>!m.c).map(m=>m.p),'#ffffff',.9,.45,'mesh');drape(D.mesh.filter(m=>m.c).map(m=>m.p),'#e2602c',1.25,.5,'mesh');drape([[...D.site,D.site[0]],[...D.z3.bnd,D.z3.bnd[0]]],'#2b4a3c',1.8,.4,'site')
 controls=new T.MapControls(camera,$('web'));Object.assign(controls,{enableDamping:true,dampingFactor:.12,maxDistance:5200,minDistance:30,maxPolarAngle:1.46,zoomSpeed:.8,zoomToCursor:false,screenSpacePanning:false});controls.addEventListener('change',()=>dirty=true)
 document.body.dataset.mode='model';resize();setup();labels();const [p,t]=camPos(stops[0]);camera.position.copy(p);controls.target.copy(t);applyLayers();story();fold(small);dock();light(true)
 requestAnimationFrame(frame);setTimeout(()=>{$('loading').remove();toast(matchMedia('(pointer:coarse)').matches?'Drag to move. Pinch to zoom. Use two fingers to turn.':'Drag or WASD to move. Right-drag or Q/E to turn. Scroll to zoom.',7000)},60)
}
boot()
