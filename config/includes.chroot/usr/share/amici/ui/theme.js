(function(){
var T0='light';try{T0=localStorage.getItem('amici_theme')||'light'}catch(e){}
var mo=new MutationObserver(function(){if(document.body&&!window.WIZ){document.body.classList.add(T0);mo.disconnect()}});mo.observe(document.documentElement,{childList:true});
var WALLS=['cloud','sky','peach','lilac','mint','dusk','pearl','night'];
window.WALLS=WALLS;
if(location.search.indexOf('embed')>-1)document.documentElement.classList.add('embed');
function wpUrl(s){var w=(s.wallpaper_local!=null)?s.wallpaper_local:(s.wallpaper||0);return w=='custom'?'/wp/custom.png?t='+(s.wp_t||0):'/wp/'+WALLS[(+w||0)%WALLS.length]+'.png'}
function apply(s){s=s||{};var r=document.documentElement;
 var tr=(s.transparency==null?75:+s.transparency);r.style.setProperty('--ga',(0.62-tr*0.0056).toFixed(3));
 r.style.setProperty('--gl',[0,.14,.28][(s.gloss==null?1:+s.gloss)]);
 if(document.body&&!window.WIZ){var lt=(s.theme||'light')=='light';document.body.classList.toggle('light',lt);document.body.classList.toggle('dark',!lt);try{localStorage.setItem('amici_theme',lt?'light':'dark')}catch(e){}
  var u=wpUrl(s);if(document.body.dataset.wp!==u){document.body.dataset.wp=u;if(window.onWallpaper)window.onWallpaper(u);else if(!window.NOWP)document.body.style.backgroundImage="url('"+u+"')"}}
 window.PROFILE=s}
function load(){fetch('/api/profile').then(function(r){return r.json()}).then(apply).catch(function(){})}
window.applyTheme=apply;
document.addEventListener('DOMContentLoaded',function(){load();setInterval(load,4000)});
window.api=function(m,p,b){return fetch(p,{method:m,headers:{'Content-Type':'application/json','X-Amici-Local':'1'},body:b?JSON.stringify(b):undefined}).then(function(r){return r.json()}).catch(function(){return{ok:false}})};
window.snd=function(n){if(window.PROFILE&&window.PROFILE.sounds===false)return;window.api('POST','/api/sound',{name:n||'click'})};
window.esc=function(t){return String(t==null?'':t).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/"/g,'&quot;')};
})();
