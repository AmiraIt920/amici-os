(function(){
var SITE='';
try{var x=new XMLHttpRequest();x.open('GET','/api/state',false);x.send();SITE=JSON.parse(x.responseText).site||''}catch(e){}
window.U=function(u){if(!u)return '';return u.charAt(0)=='/'?SITE+u:u};
window.avatar=function(u,name,sz,i){sz=sz||32;var h=((i==null?(name||'?').length:i)*67+200)%360;
 var ini=esc((name||'?').charAt(0).toUpperCase());
 return u?'<img src="'+esc(U(u))+'" width="'+sz+'" height="'+sz+'" style="border-radius:50%;object-fit:cover;flex:none;background:hsl('+h+',60%,55%)" onerror="this.outerHTML=\'<span style=&quot;width:'+sz+'px;height:'+sz+'px;border-radius:50%;background:hsl('+h+',60%,55%);display:inline-flex;align-items:center;justify-content:center;flex:none;font-size:'+Math.round(sz*.45)+'px&quot;>'+ini+'</span>\'">'
  :'<span style="width:'+sz+'px;height:'+sz+'px;border-radius:50%;background:hsl('+h+',60%,55%);display:inline-flex;align-items:center;justify-content:center;flex:none;font-size:'+Math.round(sz*.45)+'px">'+ini+'</span>'};
window.postHTML=function(p){var u=p.user||{};var im=(p.images||[]).slice(0,4).map(function(x){return '<img class="pm" src="'+esc(U(x.thumb_url||x.image_url))+'">'}).join('');
 var v=p.video_url?'<video class="pm" controls preload="metadata" src="'+esc(U(p.video_url))+'"></video>':'';
 return '<div class="it"><div class="ah">'+avatar(u.avatar_url,u.username,26)+'<b>'+esc(u.username||'')+'</b></div>'+(p.content?'<div class="tx">'+esc(p.content)+'</div>':'')+im+v+'<small>нравится '+(p.likes_count||0)+' · комментариев '+(p.comments_count||0)+'</small></div>'};
window.listOf=function(j){return Array.isArray(j)?j:((j&&j.results)||[])};
var st=document.createElement('style');
st.textContent='.pm{display:block;width:100%;border-radius:12px;margin:8px 0;max-height:220px;object-fit:cover}.ah{display:flex;align-items:center;gap:8px;margin-bottom:6px}.tx{white-space:pre-wrap;word-break:break-word}';
document.head.appendChild(st);
})();
