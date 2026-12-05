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
 window.api('GET','/api/music/stream?video_id='+encodeURIComponent(id)).then(function(r){
  if(r&&r.ok&&r.url)return cb(r.url);
  var why=(r&&r.detail)||'';
  window.api('GET','/api/music/audio?video_id='+encodeURIComponent(id)).then(function(r2){
   if(r2&&r2.audio_url)cb(r2.audio_url);else cb(null,why||(r2&&(r2.error||r2.detail))||'не удалось получить звук')})})};
window.ytInline=function(box,id,title){
 box.removeAttribute('data-yt');box.style.cursor='default';box.className='yti';
 box.innerHTML='<div class="ytv"></div><div class="yts">Загружаю…</div>';
 var v=box.querySelector('.ytv'),st=box.querySelector('.yts'),done=false,pl=null,wd=null;
 function audio(){
  if(pl){try{pl.destroy()}catch(e){}pl=null}
  v.innerHTML='';st.textContent='Включаю только звук…';
  window.ytAudioUrl(id,function(u,err){
   if(!u){st.innerHTML='Не получилось воспроизвести: '+(err||'')+' <button class="btn" data-yo="'+id+'" style="padding:3px 10px">Открыть в браузере</button>';return}
   v.innerHTML='<audio controls autoplay style="width:100%" src="'+u.replace(/"/g,'&quot;')+'"></audio>';st.textContent=title||'';
   var a=v.querySelector('audio');a.onerror=function(){st.textContent='Звук не загрузился'}})}
 loadAPI(function(fail){
  if(fail)return audio();
  v.innerHTML='<div></div>';
  pl=new YT.Player(v.firstChild,{width:'100%',height:'210',videoId:id,playerVars:{autoplay:1,playsinline:1,rel:0,origin:location.origin},events:{
   onReady:function(){st.textContent=title||'';wd=setTimeout(function(){if(!done)audio()},9000)},
   onStateChange:function(e){if(e.data==1){done=true;clearTimeout(wd)}},
   onError:function(){if(!done){done=true;clearTimeout(wd);audio()}}}})})};
document.addEventListener('click',function(e){var o=e.target.closest('[data-yo]');if(o){window.api('POST','/api/openurl',{url:'https://www.youtube.com/watch?v='+o.dataset.yo});return}
 var c=e.target.closest('[data-yt]');if(c)window.ytInline(c,c.dataset.yt,c.dataset.t||'')});
})();
