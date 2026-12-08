/* Стекло для окон дока и меню. Окна без композитора не умеют просвечивать,
   поэтому под ними рисуется размытый кусок обоев ровно с того места экрана, где они стоят.
   Параметры в адресе: px, py: положение окна на экране; sw, sh: размер экрана; r: скругление углов. */
(function(){
var Q={};location.search.slice(1).split('&').forEach(function(p){p=p.split('=');Q[p[0]]=decodeURIComponent(p[1]||'')});
var px=+Q.px||0,py=+Q.py||0,sw=+Q.sw||0,sh=+Q.sh||0,R=+Q.r||0;
var st=document.createElement('style');
st.textContent='html,body{background:transparent!important}body{border:0!important}'
+'#gl{position:fixed;inset:0;overflow:hidden;z-index:-1;background:#a9bfe6;border-radius:'+R+'px}'
+'#gl canvas{position:absolute;max-width:none}'
+'#gl::after{content:"";position:absolute;inset:0;border-radius:'+R+'px;background:linear-gradient(180deg,rgba(255,255,255,.34),rgba(255,255,255,.1) 40%),rgba(255,255,255,.34);box-shadow:inset 0 0 0 1px rgba(255,255,255,.7),inset 0 1px 0 rgba(255,255,255,.9),inset 0 -1px 0 rgba(60,80,140,.18)}'
+'body.dark #gl::after{background:linear-gradient(180deg,rgba(255,255,255,.16),rgba(255,255,255,.03) 40%),rgba(18,20,46,.52);box-shadow:inset 0 0 0 1px rgba(255,255,255,.22),inset 0 1px 0 rgba(255,255,255,.35)}';
document.head.appendChild(st);
var gl=document.createElement('div');gl.id='gl';var cv=document.createElement('canvas');gl.appendChild(cv);
function mount(){document.body.insertBefore(gl,document.body.firstChild)}
if(document.body)mount();else document.addEventListener('DOMContentLoaded',mount);
// блюр: рисуем обои в крошечный холст и растягиваем: быстро и без тяжёлого filter
window.onWallpaper=function(u){var im=new Image();im.onload=function(){
 var W=sw||innerWidth,H=sh||innerHeight,k=12,w=Math.max(8,Math.round(W/k)),h=Math.max(8,Math.round(H/k));
 cv.width=w;cv.height=h;var x=cv.getContext('2d'),s=Math.max(W/im.width,H/im.height),dw=im.width*s/k,dh=im.height*s/k;
 x.imageSmoothingEnabled=true;x.drawImage(im,(w-dw)/2,(h-dh)/2,dw,dh);
 cv.style.cssText='left:'+(-px)+'px;top:'+(-py)+'px;width:'+W+'px;height:'+H+'px;filter:saturate(1.5)'};im.src=u};
})();
