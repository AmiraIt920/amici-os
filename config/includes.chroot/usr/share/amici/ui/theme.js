(function(){
var T0='light';try{T0=localStorage.getItem('amici_theme')||'light'}catch(e){}
var mo=new MutationObserver(function(){if(document.body&&!window.WIZ){document.body.classList.add(T0);mo.disconnect()}});mo.observe(document.documentElement,{childList:true});
var REAL=/[?&]real=1/.test(location.search)||!!window.__REAL;
if(REAL){window.NOWP=true;document.documentElement.classList.add('real');
 var rs=document.createElement('style');
 rs.textContent='html.real,html.real body,html.real body.emb,html.real body.emb.dark{background:transparent!important}'
 +'html.real body::before{content:"";position:fixed;inset:0;z-index:-1;pointer-events:none;background:linear-gradient(115deg,rgba(255,255,255,calc(.3*var(--gl,.14)/.14)),rgba(255,255,255,0) 45%),rgba(255,255,255,calc(var(--ga,.2)*.5))}'
 +'html.real body.dark::before{background:linear-gradient(115deg,rgba(255,255,255,calc(.14*var(--gl,.14)/.14)),rgba(255,255,255,0) 45%),rgba(14,16,42,calc(var(--ga,.2)*1.5))}'
 +'html.real body.light .card,html.real body.light .row{background:linear-gradient(115deg,rgba(255,255,255,calc(.4*var(--gl,.14)/.14)),rgba(255,255,255,calc(.08*var(--gl,.14)/.14)) 45%,rgba(255,255,255,calc(.16*var(--gl,.14)/.14))),rgba(255,255,255,calc(var(--ga,.2)*.9))!important;border:1px solid rgba(255,255,255,.75)!important;box-shadow:inset 0 1px 0 rgba(255,255,255,.95),0 6px 20px rgba(30,40,100,.12)!important}'
 +'html.real body.dark .card,html.real body.dark .row{background:linear-gradient(115deg,rgba(255,255,255,calc(.18*var(--gl,.14)/.14)),rgba(255,255,255,calc(.03*var(--gl,.14)/.14)) 45%,rgba(255,255,255,calc(.07*var(--gl,.14)/.14))),rgba(18,20,50,calc(var(--ga,.2)*1.6))!important;border:1px solid rgba(255,255,255,.26)!important;box-shadow:inset 0 1px 0 rgba(255,255,255,.4),0 6px 20px rgba(0,0,0,.2)!important}'
 +'html.real body.light .ci:hover,html.real body.light .ci.on{background:rgba(255,255,255,.4)}'
 +'html.real body.light .bb:not(.me){background:rgba(255,255,255,.5)}';
 document.head.appendChild(rs)}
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
function load(){window.api('GET','/api/profile').then(apply).catch(function(){})}
window.applyTheme=apply;
document.addEventListener('DOMContentLoaded',function(){load();setInterval(load,4000)});
window.api=function(m,p,b){return fetch(p,{method:m,headers:{'Content-Type':'application/json','X-Amici-Local':'1'},body:b?JSON.stringify(b):undefined}).then(function(r){return r.json()}).catch(function(){return{ok:false}})};
window.snd=function(n){if(window.PROFILE&&window.PROFILE.sounds===false)return;window.api('POST','/api/sound',{name:n||'click'})};
window.esc=function(t){return String(t==null?'':t).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/"/g,'&quot;')};
})();
