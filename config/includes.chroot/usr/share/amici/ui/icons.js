(function(){
var P={
files:'<path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/>',
browser:'<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c3 3.2 3 14.8 0 18M12 3c-3 3.2-3 14.8 0 18"/>',
terminal:'<rect x="3" y="4" width="18" height="16" rx="3"/><path d="M7 10l3 2.5L7 15M12 15h5"/>',
wifi:'<path d="M2.5 9a14 14 0 0 1 19 0M5.5 12.5a9.5 9.5 0 0 1 13 0M8.5 16a5 5 0 0 1 7 0"/><circle cx="12" cy="19" r="1.1" fill="#fff"/>',
chat:'<path d="M4 6a3 3 0 0 1 3-3h10a3 3 0 0 1 3 3v8a3 3 0 0 1-3 3H11l-5 4v-4H7a3 3 0 0 1-3-3z"/>',
store:'<path d="M5 8h14l-1 12H6z"/><path d="M9 8V6a3 3 0 0 1 6 0v2"/>',
settings:'<path d="M4 7h9M17 7h3M4 17h3M11 17h9"/><circle cx="15" cy="7" r="2"/><circle cx="9" cy="17" r="2"/>',
power:'<path d="M12 3v8"/><path d="M6.3 6.8a8 8 0 1 0 11.4 0"/>',
volume:'<path d="M4 10v4h4l5 4V6L8 10z"/><path d="M16 9a4 4 0 0 1 0 6M18.5 6.5a8 8 0 0 1 0 11"/>',
mute:'<path d="M4 10v4h4l5 4V6L8 10zM17 9l5 6M22 9l-5 6"/>',
feed:'<path d="M5 5h14M5 10h14M5 15h9M5 20h6"/>',
users:'<circle cx="9" cy="8" r="3.5"/><path d="M3 20a6 6 0 0 1 12 0"/><circle cx="17" cy="9" r="2.5"/><path d="M16 14.5a5 5 0 0 1 5 5"/>',
memories:'<path d="M12 3l2.4 5.6L20 11l-5.6 2.4L12 19l-2.4-5.6L4 11l5.6-2.4z"/>',
game:'<rect x="3" y="8" width="18" height="10" rx="5"/><path d="M8 11v4M6 13h4M16 12.5h.01M18 14.5h.01"/>',
music:'<path d="M9 18V6l10-2v12"/><circle cx="6.5" cy="18" r="2.5"/><circle cx="16.5" cy="16" r="2.5"/>',
radio:'<rect x="3" y="9" width="18" height="11" rx="3"/><path d="M7 9l10-5M8 14h5"/><circle cx="17" cy="14" r="1.2"/>',
mic:'<rect x="9" y="3" width="6" height="11" rx="3"/><path d="M5 11a7 7 0 0 0 14 0M12 18v3"/>',
heart:'<path d="M12 20s-8-4.6-8-10a4.5 4.5 0 0 1 8-2.5A4.5 4.5 0 0 1 20 10c0 5.4-8 10-8 10z"/>',
trophy:'<path d="M8 4h8v5a4 4 0 0 1-8 0zM8 6H4v1a3 3 0 0 0 4 2.8M16 6h4v1a3 3 0 0 1-4 2.8M12 13v4M9 20h6"/>',
map:'<path d="M9 4 3 6v14l6-2 6 2 6-2V4l-6 2z"/><path d="M9 4v14M15 6v14"/>',
car:'<path d="M5 16V11l2-5h10l2 5v5M3 16h18M5 16v3M19 16v3"/><circle cx="8" cy="13.5" r="1"/><circle cx="16" cy="13.5" r="1"/>',
pulse:'<path d="M3 12h4l2-5 4 10 2-5h6"/>',
wallet:'<rect x="3" y="6" width="18" height="13" rx="3"/><path d="M3 10h18M16 14.5h2"/>',
tag:'<path d="M3 12V4h8l10 10-8 8z"/><circle cx="7.5" cy="8.5" r="1.3"/>',
poll:'<path d="M5 20V10M12 20V4M19 20v-7"/>',
image:'<rect x="3" y="4" width="18" height="16" rx="3"/><circle cx="9" cy="10" r="1.8"/><path d="M4 18l5-5 4 4 3-3 4 4"/>',
info:'<circle cx="12" cy="12" r="9"/><path d="M12 11v6M12 7.5h.01"/>',
user:'<circle cx="12" cy="8" r="4"/><path d="M4 21a8 8 0 0 1 16 0"/>',
install:'<path d="M12 4v11M7.5 11 12 15.5 16.5 11M4 19h16"/>',
update:'<path d="M20 11a8 8 0 0 0-14.3-4.3L4 9M4 5v4h4M4 13a8 8 0 0 0 14.3 4.3L20 15M20 19v-4h-4"/>',
drivers:'<rect x="7" y="7" width="10" height="10" rx="2"/><path d="M9 3v3M15 3v3M9 18v3M15 18v3M3 9h3M3 15h3M18 9h3M18 15h3"/>',
office:'<path d="M6 3h8l5 5v13H6z"/><path d="M14 3v5h5M9 13h7M9 17h7"/>',
palette:'<path d="M12 3a9 9 0 1 0 0 18c1.5 0 2-1 1.3-2-.7-1.2 0-2.5 1.7-2.5H17a4 4 0 0 0 4-4C21 6.5 17 3 12 3z"/><circle cx="7.5" cy="11" r="1"/><circle cx="10" cy="7" r="1"/><circle cx="15" cy="7.5" r="1"/>',
video:'<rect x="3" y="5" width="18" height="14" rx="3"/><path d="M10 9.5v5l4.5-2.5z"/>',
code:'<path d="M8 7l-5 5 5 5M16 7l5 5-5 5M14 4l-4 16"/>',
sun:'<circle cx="12" cy="12" r="4"/><path d="M12 2v3M12 19v3M2 12h3M19 12h3M4.9 4.9l2.1 2.1M17 17l2.1 2.1M19.1 4.9 17 7M7 17l-2.1 2.1"/>',
battery:'<rect x="2" y="7" width="17" height="10" rx="2.5"/><path d="M21.5 10.5v3"/>',
send:'<path d="M4 12 20 4l-5 16-3-7z"/>',
globe:'<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c3 3.2 3 14.8 0 18M12 3c-3 3.2-3 14.8 0 18"/>',
bluetooth:'<path d="M7 7l10 10-5 4V3l5 4L7 17"/>',
keyboard:'<rect x="2.5" y="6" width="19" height="12" rx="3"/><path d="M6.5 10h.01M10 10h.01M14 10h.01M17.5 10h.01M7 14h10"/>',
printer:'<path d="M7 9V3h10v6M7 17H5a2 2 0 0 1-2-2v-4a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2v4a2 2 0 0 1-2 2h-2"/><rect x="7" y="14" width="10" height="7" rx="1"/>',
display:'<rect x="3" y="4" width="18" height="12" rx="2.5"/><path d="M9 20h6M12 16v4"/>',
play:'<path d="M8 5l11 7-11 7z"/>',
pause:'<path d="M8 5v14M16 5v14"/>',
next:'<path d="M6 5l9 7-9 7zM18 5v14"/>',
prev:'<path d="M18 5l-9 7 9 7zM6 5v14"/>',
comment:'<path d="M4 6a3 3 0 0 1 3-3h10a3 3 0 0 1 3 3v8a3 3 0 0 1-3 3h-6l-5 4v-4H7a3 3 0 0 1-3-3z"/>',
plus:'<path d="M12 5v14M5 12h14"/>',
trash:'<path d="M5 7h14M10 7V4h4v3M7 7l1 13h8l1-13"/>',
refresh:'<path d="M20 11a8 8 0 0 0-14.3-4.3L4 9M4 5v4h4M4 13a8 8 0 0 0 14.3 4.3L20 15M20 19v-4h-4"/>',
cloud:'<path d="M7 18a4 4 0 0 1-.6-7.96A6 6 0 0 1 18 9.5a4.2 4.2 0 0 1-.5 8.5z"/>',
clock:'<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3.5 2"/>',
collection:'<path d="M9 18V6l10-2v12"/><circle cx="6.5" cy="18" r="2.5"/><circle cx="16.5" cy="16" r="2.5"/>'};
var C={files:['#7aa2ff','#4f6df0'],browser:['#ffbe5c','#f27a2a'],terminal:['#57627a','#2b3345'],wifi:['#3cc8ff','#1e7ee6'],chat:['#5fe08c','#1fa760'],store:['#ff7ab8','#d6407f'],settings:['#8f9bb3','#5b6785'],power:['#ff7a7a','#e04545'],volume:['#8f7bff','#5b45e0'],mute:['#8f9bb3','#5b6785'],feed:['#7a8cff','#5a4be0'],users:['#3cc8ff','#2b8fe8'],memories:['#ffcf5c','#f09a20'],game:['#ffa24d','#e8602a'],music:['#ff6b8b','#d6336f'],radio:['#7a8599','#47516a'],mic:['#ff7ab8','#c5389f'],heart:['#ff7aa8','#e03a6e'],trophy:['#ffcf5c','#e8a020'],map:['#4fd1c5','#1e9e96'],car:['#5fe08c','#1fa760'],pulse:['#ff7a7a','#e04545'],wallet:['#4fd18a','#1e9e5e'],tag:['#ff9d5c','#e0602a'],poll:['#6c8cff','#4a5be0'],image:['#4fd1c5','#2b8fe8'],info:['#8f9bb3','#5b6785'],user:['#8f7bff','#5b45e0'],install:['#ff7ab8','#d6407f'],update:['#4fd18a','#1e9e5e'],drivers:['#4fd1c5','#1e9e96'],office:['#6c8cff','#3b5be0'],palette:['#ff7ab8','#f0792c'],video:['#ff6b6b','#d63a3a'],code:['#57627a','#2b3345'],sun:['#ffcf5c','#f09a20'],battery:['#4fd18a','#1e9e5e'],send:['#5fe08c','#1fa760'],globe:['#3cc8ff','#1e7ee6'],bluetooth:['#5aa2ff','#2f62e0'],keyboard:['#8f9bb3','#5b6785'],printer:['#9aa6c0','#5b6785'],display:['#4fd1c5','#2b8fe8'],play:['#5fe08c','#1fa760'],pause:['#ffbe5c','#f27a2a'],next:['#8f7bff','#5b45e0'],prev:['#8f7bff','#5b45e0'],comment:['#5fe08c','#1fa760'],plus:['#7a8cff','#5a4be0'],trash:['#ff7a7a','#e04545'],refresh:['#4fd18a','#1e9e5e'],cloud:['#6fc3ff','#3b8fe8'],collection:['#ff6b8b','#d6336f'],clock:['#7a8cff','#4a5be0']};
var st=document.createElement('style');
st.textContent='.ico{display:inline-flex;align-items:center;justify-content:center;border-radius:28%;position:relative;overflow:hidden;flex:none;box-shadow:inset 0 1px 0 rgba(255,255,255,.5),inset 0 -6px 12px rgba(0,0,0,.16),0 6px 14px rgba(0,0,0,.3)}.ico::before{content:"";position:absolute;inset:0;background:linear-gradient(180deg,rgba(255,255,255,.3),rgba(255,255,255,0) 52%)}.ico svg{position:relative;stroke:#fff;fill:none;stroke-width:1.9;stroke-linecap:round;stroke-linejoin:round}img.lg{border-radius:26%;display:block;object-fit:cover}';
document.head.appendChild(st);
window.ICON=function(n,sz){sz=sz||40;if(n=='logo')return '<img class="lg" src="/ui/logo.png" width="'+sz+'" height="'+sz+'">';
var c=C[n]||['#8f9bb3','#5b6785'],p=P[n]||P.info;
return '<span class="ico" style="width:'+sz+'px;height:'+sz+'px;background:linear-gradient(145deg,'+c[0]+','+c[1]+')"><svg viewBox="0 0 24 24" width="'+Math.round(sz*.56)+'" height="'+Math.round(sz*.56)+'">'+p+'</svg></span>'};
window.GLYPH=function(n,sz,w){sz=sz||20;return '<svg viewBox="0 0 24 24" width="'+sz+'" height="'+sz+'" style="stroke:currentColor;fill:none;stroke-width:'+(w||1.9)+';stroke-linecap:round;stroke-linejoin:round;vertical-align:middle">'+(P[n]||P.info)+'</svg>'};
window.ICONS=P;
})();
