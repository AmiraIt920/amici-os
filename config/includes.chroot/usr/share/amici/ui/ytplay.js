/* Встроенное воспроизведение YouTube в ленте.
   Клип: плеер YouTube с видео (сначала адрес youtube-nocookie, как на сайте, потом youtube.com).
   Если YouTube не пускает, звук включается сам: yt-dlp на этом компьютере, а если не вышло, то сервер Amici.
   У звука свой плеер: кнопка пауза/играть, перемотка, время и кнопка «Стоп», они видны всегда. */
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

var st=document.createElement('style');
st.textContent='.yti{background:rgba(80,110,200,.1);border-radius:12px;padding:8px;margin:8px 0}.yti .ytv iframe{width:100%;border-radius:10px}'
+'.yts{display:flex;flex-wrap:wrap;align-items:center;gap:6px 8px;font-size:13px;padding:6px 2px;opacity:1}.yts .ytn{flex:1;min-width:120px;opacity:.85}'
+'.yta{display:flex;align-items:center;gap:8px;padding:2px 0}.ytm{flex:1;min-width:0}.ytt{font-size:13px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}'
+'.ytr{display:block;width:100%;margin:4px 0 0;cursor:pointer}.ytx{font-size:12px;opacity:.75;white-space:nowrap}'
+'.ytb{width:38px;height:38px;border-radius:50%;border:1px solid rgba(80,100,160,.55);background:rgba(80,110,200,.28);color:inherit;font-size:15px;line-height:1;padding:0;flex:none;cursor:pointer}.ytb:hover{background:#e8456b;color:#fff;border-color:#e8456b}.ytb:disabled{opacity:.4;cursor:default}'
+'.ytq{font:inherit;font-size:12px;color:inherit;background:rgba(80,110,200,.2);border:1px solid rgba(80,100,160,.5);border-radius:14px;padding:4px 12px;cursor:pointer}.ytq:hover{background:#e8456b;color:#fff;border-color:#e8456b}';
document.head.appendChild(st);

var boxes=[],pollT=null,lastSeq=null;
var HOSTS=['https://www.youtube-nocookie.com','https://www.youtube.com'];
var YERR={2:'неверный запрос',5:'ошибка плеера',100:'видео удалено или закрыто',101:'владелец запретил показ вне YouTube',150:'владелец запретил показ вне YouTube',153:'YouTube не принял адрес страницы'};
function fm(s){s=Math.floor(s||0);return Math.floor(s/60)+':'+('0'+s%60).slice(-2)}
function newTok(b){return b._tok=(b._tok||0)+1}
// Остановить окошко: звук и плеер гасим, у поста возвращается превью клипа
function stopBox(b){newTok(b);
 var a=b.querySelector('audio');if(a){try{a.onended=a.onerror=a.onplaying=a.ontimeupdate=null;a.pause();a.removeAttribute('src');a.load()}catch(e){}}
 if(b._pl){try{b._pl.destroy()}catch(e){}b._pl=null}
 var i=boxes.indexOf(b);if(i>-1)boxes.splice(i,1);
 if(b._orig!==undefined){b.innerHTML=b._orig;b.className=b._cls;b.setAttribute('data-clip',b._cid);b.setAttribute('data-t',b._ct);b.style.cursor='pointer'}}
function stopAll(except){boxes.slice().forEach(function(b){if(b!==except)stopBox(b)})}
function poll(){if(pollT)return;pollT=setInterval(function(){window.api('GET','/api/media').then(function(m){if(!m||m.seq==null)return;if(lastSeq===null){lastSeq=m.seq;return}if(m.seq==lastSeq)return;lastSeq=m.seq;
 if(m.action=='stop'||(m.action=='claim'&&m.who!='feed'))stopAll()})},800)}
// Первое открытие из превью: запоминаем исходный вид, чтобы вернуть его по «Стоп»
function open(box,id,title){
 if(!box.classList.contains('yti')){box._orig=box.innerHTML;box._cls=box.className;box._cid=id;box._ct=title||''}
 box.removeAttribute('data-clip');box.style.cursor='default';box.className='yti';
 stopAll(box);if(boxes.indexOf(box)<0)boxes.push(box);poll();window.api('POST','/api/media',{action:'claim',who:'feed'});
 return newTok(box)}

// ── Звук с собственным плеером
function audio(box,id,title,why,tok){
 if(box._tok!==tok)return;
 if(box._pl){try{box._pl.destroy()}catch(e){}box._pl=null}
 box.innerHTML='<div class="yta"><button class="ytb" data-ypp title="Пауза / играть" disabled>&#9654;</button>'
  +'<div class="ytm"><div class="ytt"></div><input class="ytr" type="range" min="0" max="1000" value="0" data-yseek></div>'
  +'<span class="ytx">0:00</span><button class="ytb" data-ystop title="Стоп">&#9632;</button></div><div class="yts"><span class="ytn"></span></div><audio></audio>';
 box.querySelector('.ytt').textContent=title||'';
 var a=box.querySelector('audio'),pp=box.querySelector('[data-ypp]'),rg=box.querySelector('.ytr'),tm=box.querySelector('.ytx'),sn=box.querySelector('.ytn'),
     last=0,tries=0,started=false,seeking=false,loc=false;
 function say(t){sn.textContent=t||''}
 function fail(err){if(box._tok!==tok)return;pp.disabled=true;rg.disabled=true;
  box.querySelector('.yts').innerHTML='<span class="ytn">Не получилось воспроизвести: '+window.esc(err||'')+'</span><button class="ytq" data-yo="'+id+'">Открыть в браузере</button>'}
 say((why?why+'. ':'')+'Загружаю звук (до минуты)…');
 window.ytAudioUrl(id,function(u,err){
  if(box._tok!==tok)return;
  if(!u)return fail(err||'нет звука');
  loc=u.indexOf('/api/music/file')>-1;
  // если звук оборвался раньше конца трека, загружаем файл заново и продолжаем с того же места
  function resume(){if(box._tok!==tok)return;tries++;var t=last;say('Продолжаю с '+fm(t)+'…');a.onloadedmetadata=function(){a.onloadedmetadata=null;try{a.currentTime=t}catch(e){}a.play()};a.src=loc?u+'&r='+tries:u;a.load()}
  a.onplaying=function(){started=true;pp.disabled=false;pp.innerHTML='&#10074;&#10074;';say(why?why+' — играет только звук':'')};
  a.onpause=function(){pp.innerHTML='&#9654;'};
  a.ontimeupdate=function(){if(a.currentTime>last)last=a.currentTime;var d=a.duration;if(isFinite(d)&&d>0){if(!seeking)rg.value=Math.round(a.currentTime/d*1000);tm.textContent=fm(a.currentTime)+' / '+fm(d)}else tm.textContent=fm(a.currentTime)};
  a.onended=function(){var d=a.duration;if(box._tok===tok&&tries<4&&(!isFinite(d)||last<d-3))resume();else{pp.innerHTML='&#9654;';rg.value=0;last=0}};
  a.onerror=function(){if(box._tok!==tok)return;if(started&&tries<4)resume();else fail('звук не загрузился')};
  rg.oninput=function(){seeking=true;var d=a.duration;if(isFinite(d)&&d>0){a.currentTime=rg.value/1000*d;last=a.currentTime}};
  rg.onchange=function(){seeking=false};
  pp.disabled=false;a.src=u;
  var pr=a.play();if(pr&&pr.catch)pr.catch(function(){say('Нажми ▶, чтобы начать')})})}

// ── Клип с видео
function video(box,id,title){
 var tok=open(box,id,title),hi=0,done=false,wd=null,pl=null;
 box.innerHTML='<div class="ytv"></div><div class="yts"><span class="ytn">Загружаю клип…</span><button class="ytq" data-yaud>Только звук</button><button class="ytq" data-ystop>&#9632; Закрыть</button></div>';
 var v=box.querySelector('.ytv'),n=box.querySelector('.ytn');
 var w=Math.max(260,(box.clientWidth||400)-16),h=Math.round(w*9/16);
 function live(){return box._tok===tok&&boxes.indexOf(box)>-1}
 // не получилось: другой адрес плеера, а если и он не вышел, включаем звук сами
 function fail(code,why){clearTimeout(wd);if(!live())return;
  if(box._pl){try{box._pl.destroy()}catch(x){}box._pl=null}v.innerHTML='';
  if(code!=100&&code!=101&&code!=150&&hi+1<HOSTS.length){hi++;return attempt()}
  audio(box,id,title,'Видео недоступно ('+why+')',tok)}
 function attempt(){done=false;clearTimeout(wd);n.textContent=hi?'Пробую другой способ…':'Загружаю клип…';
  loadAPI(function(f){
   if(!live())return;
   if(f)return audio(box,id,title,'Нет связи с плеером YouTube',tok);
   v.innerHTML='<div></div>';
   pl=box._pl=new YT.Player(v.firstChild,{width:'100%',height:String(h),videoId:id,host:HOSTS[hi],playerVars:{autoplay:1,playsinline:1,rel:0,origin:location.origin,modestbranding:1},events:{
    onReady:function(){if(!live()||box._pl!==pl)return;n.textContent=title||'';wd=setTimeout(function(){if(!done&&live())fail(0,'YouTube не отвечает')},12000)},
    onStateChange:function(e){if(!live()||box._pl!==pl)return;if(e.data==1||e.data==3){done=true;clearTimeout(wd)}},
    onError:function(e){if(!live()||box._pl!==pl)return;fail(e.data,YERR[e.data]||('ошибка YouTube '+e.data))}}})})}
 attempt()}

window.ytClip=video;
window.ytInline=function(box,id,title){var tok=open(box,id,title);audio(box,id,title,'',tok)};

document.addEventListener('click',function(e){var t,bx;
 if(t=e.target.closest('[data-yo]')){window.api('POST','/api/openurl',{url:'https://www.youtube.com/watch?v='+t.dataset.yo});return}
 if(t=e.target.closest('[data-ystop]')){bx=t.closest('.yti');if(bx)stopBox(bx);return}
 if(t=e.target.closest('[data-yaud]')){bx=t.closest('.yti');if(bx){var k=newTok(bx);audio(bx,bx._cid,bx._ct,'',k)}return}
 if(t=e.target.closest('[data-ypp]')){bx=t.closest('.yti');var a=bx&&bx.querySelector('audio');if(a){if(a.ended)a.currentTime=0;if(a.paused){var p=a.play();if(p&&p.catch)p.catch(function(){})}else a.pause()}return}
 if(e.target.closest('[data-yseek]'))return;
 var c=e.target.closest('[data-clip]');if(c&&!c.classList.contains('yti'))return video(c,c.dataset.clip,c.dataset.t||'')});
})();
