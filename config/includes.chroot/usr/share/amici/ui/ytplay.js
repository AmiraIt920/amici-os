/* Встроенное воспроизведение YouTube: плеер YouTube (с видео), если он заблокирован — звук через yt-dlp на этом компьютере,
   если и это не вышло — звук через сервер Amici. */
(function(){
var waiting=[],loading=false;
function loadAPI(cb){
 if(window.YT&&YT.Player)return cb();
 waiting.push(cb);if(loading)return;loading=true;
 var prev=window.onYouTubeIframeAPIReady;
 window.onYouTubeIframeAPIReady=function(){if(prev)try{prev()}catch(e){}waiting.splice(0).forEach(function(f){f()})};
 var s=document.createElement('script');s.src='https://www.youtube.com/iframe_api';
 s.onerror=function(){loading=false;waiting.splice(0).forEach(function(f){f(true)})};document.head.appendChild(s);
}
window.ytLoadAPI=loadAPI;
// Звук без встраивания: сначала yt-dlp на этом компьютере, потом сервер Amici. cb(url|null, ошибка)
window.ytAudioUrl=function(id,cb){
 var base=location.protocol=='https:'?'http://127.0.0.1:8765':'';
 window.api('GET','/api/music/prepare?video_id='+encodeURIComponent(id)).then(function(r){
  if(r&&r.ok)return cb(base+'/api/music/file?video_id='+encodeURIComponent(id));
  var why=(r&&r.detail)||'';
  window.api('GET','/api/music/audio?video_id='+encodeURIComponent(id)).then(function(r2){
   if(r2&&r2.audio_url)cb(r2.audio_url);else cb(null,why||(r2&&(r2.error||r2.detail))||'не удалось получить звук')})})};
var boxes=[],pollT=null,lastSeq=null;
function stopBox(b){var a=b.querySelector('audio');if(a){try{a.pause();a.removeAttribute('src');a.load()}catch(e){}}
 if(b._pl){try{b._pl.destroy()}catch(e){}b._pl=null}
 var i=boxes.indexOf(b);if(i>-1)boxes.splice(i,1);
 if(b._orig!==undefined){b.innerHTML=b._orig;b.className=b._cls;b.setAttribute('data-clip',b._cid);b.setAttribute('data-t',b._ct);b.style.cursor='pointer';b._dead=false;return}
 b._dead=true;var st=b.querySelector('.yts');if(st&&!/Не получилось/.test(st.textContent))st.textContent='Остановлено'}
function stopAll(except){boxes.slice().forEach(function(b){if(b!==except)stopBox(b)})}
function poll(){if(pollT)return;pollT=setInterval(function(){window.api('GET','/api/media').then(function(m){if(lastSeq===null){lastSeq=m.seq;return}if(m.seq==lastSeq)return;lastSeq=m.seq;
 if(m.action=='stop'||(m.action=='claim'&&m.who!='feed'))stopAll()})},800)}
// Песня в ленте: сначала звук через yt-dlp на этом компьютере (так надёжнее), затем плеер YouTube
function ytInlineOld(box,id,title){
 box.removeAttribute('data-yt');box.style.cursor='default';box.className='yti';
 stopAll(box);boxes.push(box);poll();window.api('POST','/api/media',{action:'claim',who:'feed'});
 box.innerHTML='<div class="ytv"></div><div class="yts">Загружаю трек (до минуты)…</div>';
 var v=box.querySelector('.ytv'),st=box.querySelector('.yts'),done=false,wd=null;
 function giveUp(err){if(box._dead)return;st.innerHTML='Не получилось воспроизвести: '+(err||'')+' <button class="btn" data-yo="'+id+'" style="padding:3px 10px">Открыть в браузере</button>'}
 function embed(why){
  if(box._dead)return;st.textContent='Пробую плеер YouTube…';
  loadAPI(function(fail){if(fail||box._dead)return giveUp(why);
   v.innerHTML='<div></div>';
   box._pl=new YT.Player(v.firstChild,{width:'100%',height:'210',videoId:id,playerVars:{autoplay:1,playsinline:1,rel:0,origin:location.origin},events:{
    onReady:function(){st.textContent=title||'';wd=setTimeout(function(){if(!done&&!box._dead){try{box._pl.destroy()}catch(e){}box._pl=null;v.innerHTML='';giveUp(why||'YouTube не отвечает')}},9000)},
    onStateChange:function(e){if(e.data==1){done=true;clearTimeout(wd)}},
    onError:function(e){if(!done){done=true;clearTimeout(wd);try{box._pl.destroy()}catch(x){}box._pl=null;v.innerHTML='';giveUp(why||('ошибка YouTube '+e.data))}}}})})}
 window.ytAudioUrl(id,function(u,err){
  if(box._dead)return;
  if(!u)return embed(err);
  v.innerHTML='<audio controls autoplay style="width:100%"></audio>';var a=v.querySelector('audio'),last=0,tries=0,started=false,loc=u.indexOf('/api/music/file')>-1;
  function fm(s){s=Math.floor(s||0);return Math.floor(s/60)+':'+('0'+s%60).slice(-2)}
  // если звук оборвался раньше конца трека, загружаем файл заново и продолжаем с того же места
  function resume(){if(box._dead)return;tries++;var t=last;st.textContent='Продолжаю с '+fm(t)+'…';a.onloadedmetadata=function(){a.onloadedmetadata=null;try{a.currentTime=t}catch(e){}a.play()};a.src=loc?u+'&r='+tries:u;a.load()}
  a.onplaying=function(){started=true;st.textContent=title||''};
  a.ontimeupdate=function(){if(a.currentTime>last)last=a.currentTime};
  a.onended=function(){var d=a.duration;if(!box._dead&&tries<4&&(!isFinite(d)||last<d-3))resume()};
  a.onerror=function(){if(box._dead)return;if(started&&tries<4)resume();else{v.innerHTML='';embed('звук не загрузился')}};
  a.src=u;st.textContent=title||''})}
window.ytInline=ytInlineOld;
var YERR={2:'неверный запрос',5:'ошибка плеера',100:'видео удалено или закрыто',101:'владелец запретил показ вне YouTube',150:'владелец запретил показ вне YouTube',153:'YouTube не принял адрес страницы'};
// Нажали ▶ в посте: показываем клип целиком прямо в ленте (плеер YouTube, как в веб-версии)
window.ytClip=function(box,id,title){
 box._orig=box.innerHTML;box._cls=box.className;box._cid=id;box._ct=title||'';
 box.removeAttribute('data-clip');box.style.cursor='default';box.className='yti';
 stopAll(box);boxes.push(box);poll();window.api('POST','/api/media',{action:'claim',who:'feed'});
 box.innerHTML='<div class="ytv"></div><div class="yts">Загружаю клип…</div>';
 var v=box.querySelector('.ytv'),st=box.querySelector('.yts'),done=false,wd=null;
 var w=Math.max(260,(box.clientWidth||400)-16),h=Math.round(w*9/16);
 function err(why){if(box._dead||done&&box._failed)return;done=true;box._failed=true;clearTimeout(wd);
  if(box._pl){try{box._pl.destroy()}catch(x){}box._pl=null}v.innerHTML='';
  st.innerHTML='Клип не открылся: '+window.esc(why)+'<br><button class="btn" data-ao="'+id+'" style="padding:4px 12px;margin-top:6px">Только звук</button> <button class="btn" data-yo="'+id+'" style="padding:4px 12px;margin-top:6px">Открыть в браузере</button>'}
 loadAPI(function(fail){
  if(fail||box._dead)return err('нет связи с YouTube');
  v.innerHTML='<div></div>';
  box._pl=new YT.Player(v.firstChild,{width:'100%',height:String(h),videoId:id,playerVars:{autoplay:1,playsinline:1,rel:0,origin:location.origin,modestbranding:1},events:{
   onReady:function(){st.textContent=title||'';wd=setTimeout(function(){if(!done&&!box._dead)err('YouTube не отвечает')},12000)},
   onStateChange:function(e){if(e.data==1){done=true;clearTimeout(wd)}},
   onError:function(e){err(YERR[e.data]||('ошибка YouTube '+e.data))}}})})};
document.addEventListener('click',function(e){
 var o=e.target.closest('[data-yo]');if(o){window.api('POST','/api/openurl',{url:'https://www.youtube.com/watch?v='+o.dataset.yo});return}
 var ao=e.target.closest('[data-ao]');if(ao){var bx=ao.closest('.yti');if(bx){bx.removeAttribute('data-clip');ytInlineOld(bx,ao.dataset.ao,bx._ct||'')}return}
 var c=e.target.closest('[data-clip]');if(c&&!c.classList.contains('yti'))return window.ytClip(c,c.dataset.clip,c.dataset.t||'');
 var y=e.target.closest('[data-yt]');if(y)window.ytInline(y,y.dataset.yt,y.dataset.t||'')});
})();
