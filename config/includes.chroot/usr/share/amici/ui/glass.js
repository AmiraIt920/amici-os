/* Стекло для окон дока и меню. Окна без композитора не умеют просвечивать,
   поэтому под ними рисуется размытый кусок обоев ровно с того места экрана, где они стоят.
   Параметры в адресе: px, py: положение окна на экране; sw, sh: размер экрана; r: скругление углов. */
(function(){
var Q={};location.search.slice(1).split('&').forEach(function(p){p=p.split('=');Q[p[0]]=decodeURIComponent(p[1]||'')});
var Z=+Q.z||1,REAL=Q.real=='1',px=(+Q.px||0)/Z,py=(+Q.py||0)/Z,sw=(+Q.sw||0)/Z,sh=(+Q.sh||0)/Z,R=(+Q.r||0)/Z;
var TN=(+Q.t||16)/100;if(REAL)TN=Math.max(.05,TN-.07);
var M=(TN/.2).toFixed(3);                       // доля от настройки «Прозрачность стекла» (--ga задаёт theme.js)
function gl(a){return 'calc('+a+'*var(--gl,.14)/.14)'}   // сила блика из настройки «Глянец» (--gl)
var st=document.createElement('style');
st.textContent='html,body{background:transparent!important}body{border:0!important}'
+'#gl{position:fixed;inset:0;overflow:hidden;z-index:-1;background:'+(REAL?'#dfe7ff':'#a9bfe6')+';border-radius:'+R+'px}'
+'#gl canvas{position:absolute;max-width:none}'
+(REAL?'body.dark #gl{background:#181b38}':'')
// стекло: лёгкая дымка, косой блик, яркая кромка
+'#gl::after{content:"";position:absolute;inset:0;border-radius:'+R+'px;'
+'background:linear-gradient(115deg,rgba(255,255,255,'+gl(.42)+') 0%,rgba(255,255,255,'+gl(.08)+') 28%,rgba(255,255,255,0) 52%,rgba(255,255,255,'+gl(.16)+') 100%),linear-gradient(180deg,rgba(255,255,255,'+gl(.3)+'),rgba(255,255,255,0) 46%),rgba(255,255,255,calc(var(--ga,.2)*'+M+'));'
+'box-shadow:inset 0 0 0 1px rgba(255,255,255,.6),inset 0 1.5px 0 rgba(255,255,255,.95),inset 0 -1px 0 rgba(255,255,255,.3),inset 0 0 18px rgba(255,255,255,.12)}'
+'body.dark #gl::after{background:linear-gradient(115deg,rgba(255,255,255,'+gl(.26)+') 0%,rgba(255,255,255,'+gl(.04)+') 28%,rgba(255,255,255,0) 52%,rgba(255,255,255,'+gl(.08)+') 100%),linear-gradient(180deg,rgba(255,255,255,'+gl(.18)+'),rgba(255,255,255,0) 46%),rgba(16,18,40,calc(var(--ga,.2)*'+(M*1.4).toFixed(3)+'));box-shadow:inset 0 0 0 1px rgba(255,255,255,.28),inset 0 1.5px 0 rgba(255,255,255,.5),inset 0 0 18px rgba(255,255,255,.05)}';
document.head.appendChild(st);
var gl=document.createElement('div');gl.id='gl';var cv=document.createElement('canvas');gl.appendChild(cv);
function mount(){document.body.insertBefore(gl,document.body.firstChild)}
if(document.body)mount();else document.addEventListener('DOMContentLoaded',mount);
// блюр: рисуем обои в крошечный холст и растягиваем: быстро и без тяжёлого filter
window.onWallpaper=function(u){if(REAL)return;var im=new Image();im.onload=function(){
 var W=sw||innerWidth,H=sh||innerHeight,k=14,w=Math.max(8,Math.round(W/k)),h=Math.max(8,Math.round(H/k));
 cv.width=w;cv.height=h;var x=cv.getContext('2d'),s=Math.max(W/im.width,H/im.height),dw=im.width*s/k,dh=im.height*s/k;
 x.imageSmoothingEnabled=true;x.drawImage(im,(w-dw)/2,(h-dh)/2,dw,dh);
 cv.style.cssText='left:'+(-px)+'px;top:'+(-py)+'px;width:'+W+'px;height:'+H+'px;filter:saturate(1.7) brightness(1.06)'};im.src=u};
// окно дока меняет ширину и сдвигается: переносим кусок обоев под новое место
window.glassMove=function(nx,ny){px=nx/Z;py=ny/Z;if(cv.style.width){cv.style.left=(-px)+'px';cv.style.top=(-py)+'px'}};
})();
