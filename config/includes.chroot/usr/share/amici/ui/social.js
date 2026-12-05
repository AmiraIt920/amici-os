(function(){
var SITE='';
try{var x=new XMLHttpRequest();x.open('GET','/api/state',false);x.send();SITE=JSON.parse(x.responseText).site||''}catch(e){}
window.U=function(u){if(!u)return '';if(u.charAt(0)=='/')return SITE+u;
 try{var a=document.createElement('a');a.href=u;var s=document.createElement('a');s.href=SITE;
  if(a.hostname==s.hostname&&a.protocol=='http:'&&s.protocol=='https:')return u.replace('http://','https://')}catch(e){}return u};
window.avatar=function(u,name,sz,i){sz=sz||32;var h=((i==null?(name||'?').length:i)*67+200)%360;
 var ini=esc((name||'?').charAt(0).toUpperCase());
 var fb='<span style="width:'+sz+'px;height:'+sz+'px;border-radius:50%;background:hsl('+h+',60%,55%);display:inline-flex;align-items:center;justify-content:center;flex:none;font-size:'+Math.round(sz*.45)+'px">'+ini+'</span>';
 return u?'<img src="'+esc(U(u))+'" width="'+sz+'" height="'+sz+'" style="border-radius:50%;object-fit:cover;flex:none;background:hsl('+h+',60%,55%)" onerror="this.outerHTML=this.dataset.fb" data-fb="'+esc(fb)+'">':fb};
function img(thumb,full){var t=U(thumb||full),f=U(full||thumb);
 return '<img class="pm" src="'+esc(t)+'" onerror="if(this.dataset.f&&this.src!==this.dataset.f){this.src=this.dataset.f}else{this.outerHTML=\'<div class=&quot;miss&quot;>изображение недоступно</div>\'}" data-f="'+esc(f)+'">'}
function card(ic,title,sub,url){return '<div class="cd"'+(url?' data-url="'+esc(url)+'" style="cursor:pointer"':'')+'><span class="ci">'+ic+'</span><div><b>'+esc(title||'')+'</b><small>'+esc(sub||'')+'</small></div></div>'}
window.postHTML=function(p){var u=p.user||{},h='';
 (p.images||[]).slice(0,4).forEach(function(x){h+=img(x.thumb_url,x.image_url)});
 var pl=p.place;if(pl){var pi=pl.image_url||((pl.images||[])[0]||{}).image_url||((pl.images||[])[0]||{}).thumb_url;if(pi)h+=img(pi,pi);
  h+=card(ICON('map',34),pl.title,[pl.city,pl.country].filter(Boolean).join(', '))}
 var so=p.song;if(so){var yt=(so.source||'').toLowerCase().indexOf('youtube')>-1&&so.external_id;
  if(yt)h+=img('https://i.ytimg.com/vi/'+so.external_id+'/mqdefault.jpg',null);
  h+=card(ICON('music',34),so.title,so.artist||'',so.url||(yt?'https://www.youtube.com/watch?v='+so.external_id:''))}
 var tp=p.travel_plan;if(tp){if(tp.cover_image)h+=img(tp.cover_image,tp.cover_image);
  h+=card(ICON('map',34),tp.title,[tp.start_date,tp.end_date].filter(Boolean).join(' – ')+(tp.duration_days?' · '+tp.duration_days+' дн.':'')+(tp.stops_count?' · остановок: '+tp.stops_count:'')+(tp.members_count?' · участников: '+tp.members_count:''))}
 var po=p.poll;if(po){h+='<div class="cd" style="display:block"><b>'+esc(po.question||'')+'</b>'+(po.options||[]).map(function(o){return '<div class="op"><span>'+esc((o.emoji?o.emoji+' ':'')+(o.text||''))+'</span><span>'+(o.vote_count!=null?o.vote_count:'')+'</span></div>'}).join('')+'</div>'}
 if(p.video_url)h+=videoHTML(p.video_url);
 return '<div class="it"><div class="ah">'+avatar(u.avatar_url,u.username,26)+'<b>'+esc(u.username||'')+'</b></div>'+(p.content?'<div class="tx">'+esc(p.content)+'</div>':'')+h+'<small>нравится '+(p.likes_count||0)+' · комментариев '+(p.comments_count||0)+'</small></div>'};
window.videoHTML=function(u){u=U(u);return '<div class="vp" data-v="'+esc(u)+'"><video class="pm" preload="metadata" playsinline src="'+esc(u)+'#t=0.1"></video><button class="vpb" title="Воспроизвести">&#9654;</button><button class="vpx" title="Открыть во внешнем плеере">&#10530;</button></div>'};
function vext(u){api('POST','/api/playvideo',{url:u})}
document.addEventListener('click',function(e){var x=e.target.closest('.vpx');if(x){var v0=x.closest('.vp');var vv=v0.querySelector('video');vv.pause();vext(v0.dataset.v);return}
 var b=e.target.closest('.vpb');if(!b)return;var w=b.closest('.vp'),v=w.querySelector('video');b.style.display='none';v.controls=true;
 v.onerror=function(){b.style.display='';v.controls=false;vext(w.dataset.v)};
 var pr=v.play();if(pr&&pr.catch)pr.catch(function(){vext(w.dataset.v)})});
window.listOf=function(j){return Array.isArray(j)?j:((j&&j.results)||[])};
document.addEventListener('click',function(e){var b=e.target.closest('[data-url]');if(b)api('POST','/api/openurl',{url:b.dataset.url})});
var st=document.createElement('style');
st.textContent='.vp{position:relative}.vp .pm{max-height:260px;background:#000}.vpb{position:absolute;left:50%;top:50%;width:54px;height:54px;margin:-27px 0 0 -27px;border-radius:50%;border:2px solid rgba(255,255,255,.9);background:rgba(0,0,0,.45);color:#fff;font-size:22px;cursor:pointer;padding:0 0 0 4px}.vpx{position:absolute;right:8px;top:8px;border:0;border-radius:10px;background:rgba(0,0,0,.45);color:#fff;font-size:15px;padding:3px 8px;cursor:pointer}.pm{display:block;width:100%;border-radius:12px;margin:8px 0;max-height:220px;object-fit:cover}.ah{display:flex;align-items:center;gap:8px;margin-bottom:6px}.tx{white-space:pre-wrap;word-break:break-word}.cd{display:flex;align-items:center;gap:10px;background:rgba(255,255,255,.12);border-radius:12px;padding:8px 10px;margin:8px 0}.cd small{display:block;opacity:.75;margin-top:2px}.ci{flex:none}.miss{padding:14px;text-align:center;opacity:.6;font-size:12px;background:rgba(255,255,255,.08);border-radius:12px;margin:8px 0}.op{display:flex;justify-content:space-between;padding:4px 0;font-size:13px;border-top:1px solid rgba(255,255,255,.12);margin-top:4px}';
document.head.appendChild(st);
})();
