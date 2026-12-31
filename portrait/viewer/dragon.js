import {THREE as T} from './vendor/luna-three.js';
const scene=new T.Scene(), camera=new T.PerspectiveCamera(38,1,.1,100);
const renderer=new T.WebGLRenderer({antialias:true,alpha:true});renderer.setPixelRatio(Math.min(devicePixelRatio,2));document.body.prepend(renderer.domElement);
const dragon=new T.Group();scene.add(dragon);camera.position.set(0,1.7,7.4);camera.lookAt(0,1.45,0);
scene.add(new T.AmbientLight(0x9edfff,2));const light=new T.DirectionalLight(0xd8faff,3);light.position.set(3,5,4);scene.add(light);const rim=new T.PointLight(0x396aff,10,12);rim.position.set(-3,2,-2);scene.add(rim);
const skin=new T.MeshStandardMaterial({color:0x0789ca,emissive:0x005a87,emissiveIntensity:.65,roughness:.35,metalness:.25});
const pale=new T.MeshStandardMaterial({color:0x6deaff,emissive:0x098ab0,emissiveIntensity:.5,roughness:.4});
const dark=new T.MeshStandardMaterial({color:0x02182c,roughness:.25});
const white=new T.MeshStandardMaterial({color:0xe9ffff,emissive:0x88ddff,emissiveIntensity:.4});
const membrane=new T.MeshStandardMaterial({color:0x28caff,emissive:0x1177bb,emissiveIntensity:.8,side:T.DoubleSide,transparent:true,opacity:.75,roughness:.45});
function ball(parent,mat,x,y,z,sx,sy,sz){const m=new T.Mesh(new T.SphereGeometry(1,32,20),mat);m.position.set(x,y,z);m.scale.set(sx,sy,sz);parent.add(m);return m;}
function tube(parent,points,r,mat){const curve=new T.CatmullRomCurve3(points.map(p=>new T.Vector3(...p)));const m=new T.Mesh(new T.TubeGeometry(curve,28,r,10,false),mat);parent.add(m);return m;}
ball(dragon,skin,0,.88,0,.59,.78,.48);ball(dragon,pale,0,.87,.36,.43,.59,.19);
const head=new T.Group();head.position.set(0,1.94,.06);dragon.add(head);ball(head,skin,0,0,0,.79,.68,.61);
ball(head,pale,0,-.25,.48,.49,.28,.34);
const eyes=[];for(const s of [-1,1]){const eye=ball(head,white,s*.32,.12,.49,.22,.28,.13);eyes.push(eye);ball(head,dark,s*.32,.11,.60,.13,.19,.055);ball(head,white,s*.36,.18,.645,.045,.055,.025);ball(head,dark,s*.15,-.19,.77,.045,.035,.025);const horn=new T.Mesh(new T.ConeGeometry(.15,.49,24),pale);horn.position.set(s*.48,.64,-.02);horn.rotation.z=-s*.34;head.add(horn);ball(dragon,skin,s*.48,.83,.22,.19,.37,.22).rotation.z=s*.45;ball(dragon,pale,s*.37,.22,.25,.29,.19,.35);}
const jaw=ball(head,dark,0,-.37,.69,.25,.035,.075);
const wings=[];for(const s of [-1,1]){const w=new T.Group();w.position.set(s*.38,1.33,-.27);dragon.add(w);w.scale.x=s;const pts=[[0,0,0],[.66,.85,-.08],[1.51,.6,0],[1.24,.02,.02],[.89,.22,.02],[.62,-.28,.03],[.32,-.05,0]];const sh=new T.Shape();sh.moveTo(0,0);for(const p of pts.slice(1))sh.lineTo(p[0],p[1]);sh.closePath();w.add(new T.Mesh(new T.ShapeGeometry(sh),membrane));for(const p of pts.slice(1))tube(w,[[0,0,0],[(p[0])*.55,p[1]*.55,.035],p],.028,pale);wings.push(w);}
const tail=new T.Group();tail.position.set(0,.55,-.3);dragon.add(tail);tube(tail,[[0,0,0],[.5,-.12,-.25],[.95,-.05,-.13],[1.18,.28,.02]],.105,skin);const tip=new T.Mesh(new T.ConeGeometry(.14,.35,20),pale);tip.position.set(1.2,.4,.02);tip.rotation.z=-.35;tail.add(tip);
const ring=new T.Mesh(new T.TorusGeometry(1.1,.014,8,100),new T.MeshBasicMaterial({color:0x31caff}));ring.rotation.x=Math.PI/2;ring.position.y=.02;scene.add(ring);
let yaw=0,drag=false,prev=0,mode='idle';renderer.domElement.style.touchAction='none';renderer.domElement.addEventListener('pointerdown',e=>{drag=true;prev=e.clientX;renderer.domElement.setPointerCapture(e.pointerId)});renderer.domElement.addEventListener('pointermove',e=>{if(drag){yaw+=(e.clientX-prev)*.012;prev=e.clientX}});renderer.domElement.addEventListener('pointerup',()=>drag=false);renderer.domElement.addEventListener('pointercancel',()=>drag=false);
window.addEventListener('message',e=>{if(e.origin===location.origin&&e.source===parent&&['idle','thinking','speaking'].includes(e.data?.lunaState))mode=e.data.lunaState});
function size(){const w=innerWidth,h=innerHeight;renderer.setSize(w,h);camera.aspect=w/h;camera.position.z=Math.max(7.4,7.4/(camera.aspect||1));camera.updateProjectionMatrix()}window.addEventListener('resize',size);size();
function frame(ms){const t=ms/1000;dragon.rotation.y=yaw+.12*Math.sin(t*.7);dragon.position.y=.06*Math.sin(t*2);head.rotation.z=.045*Math.sin(t*1.7);head.rotation.y=.075*Math.sin(t*1.1);wings.forEach((w,i)=>w.rotation.y=(i?1:-1)*(.16+.24*Math.sin(t*(mode==='thinking'?5:2.4))));tail.rotation.y=.18*Math.sin(t*2);const blink=Math.pow(Math.max(0,Math.sin(t*1.3)),70);eyes.forEach(e=>e.scale.y=.28*(1-.85*blink));jaw.scale.y=mode==='speaking'?.04+.10*Math.abs(Math.sin(t*13)):.035;renderer.render(scene,camera);requestAnimationFrame(frame)}requestAnimationFrame(frame);
