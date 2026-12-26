const $ = id => document.getElementById(id);
const {result, replies} = drawData;
const demo = result.mode === "demo";
const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
const grouped = new Map();
for (const [user, code, clock, text] of replies) {
  if (!grouped.has(user)) grouped.set(user, []);
  grouped.get(user).push({code, clock, text});
}
const people = [...grouped.keys()].sort().map((user, i) => ({
  user, id: i+1, posts: grouped.get(user)
}));
const cutoff = "2026 年 12 月 25 日 " + result.cutoff.slice(11,16);
$("mode").textContent = demo ? "演示版" : "已开奖";
$("total").textContent = people.length;
$("count").textContent = replies.length;
$("cutoff").textContent = "截止于 " + cutoff + "（UTC+8）";
$("scope").textContent = (demo ? "本页仅为演示，正式活动于东八区 21:00 截止。" : "") +
  "统计东八区 " + cutoff + " 前可见的原帖回复，共 " + people.length + " 人参与，送出一份 ChatGPT Plus。";
$("limit").textContent = Math.floor(65536/people.length)*people.length;
$("digest").textContent = result.entries_sha256;
$("round").textContent = "drand 第 " + result.round_url.split("/").pop() + " 轮";
$("randomness").textContent = result.randomness;
$("formula").textContent = "第 " + result.group + " 组 · " + result.number + " % " + people.length + " + 1 = " + result.ticket;
$("beacon").href = result.round_url;

// 回复内容只写入文本节点，链接限定在 Threads。
function element(tag, text, cls) {
  const node = document.createElement(tag);
  node.textContent = text;
  if (cls) node.className = cls;
  return node;
}
function row({id, user, posts}) {
  const item = element("li", "", "person");
  item.append(element("span",String(id).padStart(3,"0"),"number"), element("h3", "@"+user));
  const body = element("div", "", "posts");
  for (const {code, clock, text} of latest ? [...posts].reverse() : posts) {
    const link = element("a", "", "reply");
    link.href = "https://www.threads.com/@" + user + "/post/" + code;
    link.target = "_blank";
    link.rel = "noopener";
    link.title = "查看原回复";
    link.append(element("span", text), element("time", clock));
    body.append(link);
  }
  item.append(body);
  return item;
}

const perPage = 12;
let latest = false;
function showPage(page = 1) {
  const term = $("query").value.trim().toLowerCase().replace(/^@/, "");
  const matches = people.filter(p => p.user.includes(term) || String(p.id).padStart(3,"0") === term.replace(/^#/,"") ||
    p.posts.some(post => post.text.toLowerCase().includes(term)));
  if (latest) matches.sort((a,b) => b.posts.at(-1).clock.localeCompare(a.posts.at(-1).clock));
  $("matches").hidden = !term;
  $("matches").textContent = matches.length ? "找到 " + matches.length + " 位参与者" : "没有匹配的留言，试试其他关键词。";
  $("roster").replaceChildren(...matches.slice((page-1)*perPage, page*perPage).map(row));
  const pages = Math.ceil(matches.length/perPage);
  const nav = $("pages");
  nav.replaceChildren();
  if (pages <= 1) return;
  function add(text, target, label) {
    const button = element("button", text);
    button.setAttribute("aria-label", label || "第 "+target+" 页");
    button.disabled = target < 1 || target > pages;
    if (target === page) button.setAttribute("aria-current","page");
    button.onclick = () => {
      showPage(target);
      $("list").scrollIntoView({behavior:"instant"});
    };
    nav.append(button);
  }
  add("‹", page-1, "上一页");
  for (let i=1; i<=pages; i++) {
    if (i===1 || i===pages || Math.abs(page-i)<=1) add(i,i);
    else if (i===page-2 || i===page+2) nav.append(element("span","…"));
  }
  add("›", page+1, "下一页");
}
$("query").oninput = () => showPage();
for (const button of [$("byNumber"), $("byTime")]) {
  button.onclick = () => {
    latest = button === $("byTime");
    $("byNumber").setAttribute("aria-pressed", !latest);
    $("byTime").setAttribute("aria-pressed", latest);
    showPage();
  };
}
showPage();

const song = $("song");
song.volume = 0.38;
$("music").onclick = async () => {
  if (song.paused) {
    try { await song.play(); }
    catch { $("music").title = "播放失败，请重试"; return; }
  } else song.pause();
};
song.onplay = song.onpause = () => {
  $("music").setAttribute("aria-pressed", !song.paused);
  $("music").title = song.paused ? "播放音乐" : "暂停音乐";
};
// 默认播放音乐。浏览器拦截自动播放时，等首次点击或按键再开始。
function autoplay(e) {
  if (!e?.target.closest?.("#music")) song.play().catch(() => {});
}
for (const type of ["click","keydown"]) {
  addEventListener(type, autoplay);
  song.addEventListener("play", () => removeEventListener(type, autoplay), {once:true});
}
autoplay();

// 用时间驱动飘雪，离开首屏即暂停渲染。
const snow = $("flakes");
const pen = snow.getContext("2d");
const art = document.querySelector(".art");
let snowy = true, visible = true, snowFrame, dots = [];
let globe;
function resizeSnow() {
  snow.width = snow.clientWidth;
  snow.height = snow.clientHeight;
  const bounds = art.getBoundingClientRect();
  const area = snow.getBoundingClientRect();
  globe = {
    x:bounds.left-area.left+bounds.width*.696,
    y:bounds.top-area.top+bounds.height*.48,
    radius:bounds.width*.166
  };
  dots = Array.from({length:Math.round(snow.width*snow.height/4100)}, (_,i) => ({
    x:Math.random()*snow.width, y:Math.random()*snow.height,
    size:Math.random()**3*2.6+.55, phase:Math.random()*6.28, golden:i%9===0
  }));
}
// 一束金色星尘沿水晶球外沿划过，轨迹随图片位置缩放。
function stardust(t) {
  const {x,y,radius} = globe;
  const progress = t%7 / 4.5;
  if (progress > 1.24) return;
  pen.save();
  pen.shadowColor = "#ffb33e";
  pen.shadowBlur = 8;
  for (let i=0;i<90;i++) {
    const p = progress-i/380;
    if (p<0 || p>1) continue;
    const angle = p*2.8*Math.PI;
    const wave = i*.07*Math.sin(i*13+t*4);
    const u = x - Math.sin(angle)*radius*(.57+.8*p) + wave;
    const v = y + radius*(-1.03+1.77*p-.14*Math.cos(angle)) + wave;
    pen.globalAlpha = (1-i/90)*Math.min(1,p*9,(1-p)*9);
    pen.fillStyle = i%3 ? "#ffca56" : "#fff4bf";
    pen.beginPath();
    pen.arc(u,v,i===0 ? 3 : .6+i%5*.3,0,Math.PI*2);
    pen.fill();
  }
  pen.restore();
}
function snowfall(ms) {
  const t = ms/1000;
  pen.clearRect(0,0,snow.width,snow.height);
  for (const dot of dots) {
    const {size, phase, golden} = dot;
    const x = dot.x + Math.sin(t*.8+phase)*size*10;
    const y = (dot.y+t*(golden ? 3 : 15+size*15))%snow.height;
    pen.globalAlpha = .48+.3*Math.sin(t*1.6+phase);
    pen.fillStyle = golden ? "#ffcf70" : "#fff";
    pen.beginPath();
    if (golden) {
      pen.moveTo(x-size*3,y);
      pen.lineTo(x+size*3,y);
      pen.moveTo(x,y-size*3);
      pen.lineTo(x,y+size*3);
      pen.strokeStyle = "#ffe0a3";
      pen.stroke();
    }
    pen.arc(x,y,size,0,Math.PI*2);
    pen.fill();
  }
  stardust(t);
  snowFrame = requestAnimationFrame(snowfall);
}
function setWeather() {
  cancelAnimationFrame(snowFrame);
  document.body.classList.toggle("still", !snowy);
  $("weather").setAttribute("aria-pressed", snowy);
  $("weather").title = snowy ? "关闭特效" : "开启特效";
  if (snowy && visible) snowFrame = requestAnimationFrame(snowfall);
  else pen.clearRect(0,0,snow.width,snow.height);
}
resizeSnow();
window.addEventListener("resize",resizeSnow);
new IntersectionObserver(([entry]) => {
  visible = entry.isIntersecting;
  setWeather();
}).observe(snow);
$("weather").onclick = () => { snowy = !snowy; setWeather(); };
setWeather();

const winner = $("winner");
let spinFrame, confettiFrame;
$("rulesBtn").onclick = () => $("rules").showModal();
for (const modal of document.querySelectorAll("dialog")) {
  modal.querySelector(".close").onclick = () => modal.close();
  modal.onclick = e => {
    if (e.target === modal && !modal.matches(":hover")) modal.close();
  };
}
function celebrate() {
  const canvas = $("burst");
  const ctx = canvas.getContext("2d");
  const w = canvas.width = canvas.clientWidth, h = canvas.height = canvas.clientHeight;
  const pieces = Array.from({length:105},(_,i) => ({
    dx:(Math.random()-.5)*w*1.7, dy:-Math.random()*h*1.3,
    color:["#f55b4c","#ffe2a2","#ffb637","#f8faff"][i%4]
  }));
  const start = performance.now();
  function tick(now) {
    const t = (now-start)/1000;
    ctx.clearRect(0,0,w,h);
    if (t>2) return;
    ctx.globalAlpha = Math.max(0, .9-t*.5);
    for (const {dx,dy,color} of pieces) {
      ctx.save();
      ctx.translate(w/2+dx*t, h*.32+dy*t+h*.8*t*t);
      ctx.rotate(t*6+dy);
      ctx.fillStyle = color;
      ctx.fillRect(-2,-4,4,8);
      ctx.restore();
    }
    confettiFrame = requestAnimationFrame(tick);
  }
  confettiFrame = requestAnimationFrame(tick);
}
// 每个滚筒的第 0 面固定为对应的中奖数字，旋转只控制展示。
const ticket = String(result.ticket).padStart(3,"0");
$("winnerTitle").textContent = (demo ? "试抽结果" : "圣诞幸运儿") + " · 第 " + ticket + " 号";
$("name").textContent = "@"+result.user;
$("quote").textContent = result.text;
$("source").href = result.link;
$("notice").textContent = demo ? "仅供演示 · 正式活动于东八区 21:00 截止" : "圣诞快乐，愿你心想事成！";

const drums = [...ticket].map((digit, column) => {
  const reel = element("div", "", "reel");
  const drum = element("div", "", "drum");
  for (let i=0; i<12; i++) {
    const face = element("span", "", "face");
    face.style.setProperty("--angle", i*30+"deg");
    if (i%2) {
      const toy = element("span", "", "toy");
      const n = (column*3 + (i-1)/2) % 9;
      toy.style.backgroundPosition = (n%3)*50 + "% " + Math.floor(n/3)*50 + "%";
      face.append(toy);
    } else {
      face.dataset.digit = (Number(digit)+i/2)%10;
    }
    drum.append(face);
  }
  reel.append(drum);
  $("reels").append(reel);
  return drum;
});
// 灯泡坐标对应机身原图的两侧和底部。
function bulb(x,y,index) {
  const light = element("i","","bulb");
  light.style.left = x/1610*100+"%";
  light.style.top = y/977*100+"%";
  light.style.animationDelay = -index*.14+"s";
  $("reels").parentElement.append(light);
}
for (let i=0;i<7;i++) {
  bulb(72,378+i*81,i);
  bulb(1465,378+i*81,i);
}
for (let i=0;i<13;i++) bulb(195+i*95,913,7+Math.min(i,12-i));

const chime = new Audio("assets/stop.wav");
chime.volume = .45;
let touchSpin = false;
function vibrate(ms) {
  if (!touchSpin || document.hidden) return;
  try { navigator.vibrate?.(ms); }
  catch { /* 浏览器限制震动时，仍然正常揭晓。 */ }
}
function stopDrum(drum,index) {
  drum.style.transform = "";
  drum.parentElement.classList.add("stopped");
  vibrate(index === drums.length-1 ? 48 : 18);
  if (!song.paused) {
    chime.currentTime = 0;
    chime.playbackRate = .9 + index*.12;
    chime.play().catch(() => {});
  }
}
function finish() {
  cancelAnimationFrame(spinFrame);
  drums.forEach(drum => { drum.style.transform = ""; });
  winner.classList.remove("rolling");
  $("spinning").hidden = true;
  $("spinTitle").textContent = "再次下拉可重播本次结果";
  lever.disabled = false;
  if (snowy) celebrate();
}
const lever = $("lever");
const handle = lever.parentElement;
let drag, launchTimer;
function resetHandle() {
  if (drag) touchSpin = false;
  drag = null;
  handle.classList.remove("dragging");
  handle.style.removeProperty("--pull");
}
function prepareReels() {
  cancelAnimationFrame(confettiFrame);
  $("burst").width = 0;
  winner.classList.remove("rolling");
  winner.classList.add("ready");
  drums.forEach(drum => drum.parentElement.classList.remove("stopped"));
  $("spinning").hidden = false;
  $("spinTitle").textContent = "按住右侧红球，向下拉到底";
}
function ready() {
  touchSpin = false;
  prepareReels();
  lever.disabled = false;
  if (!winner.open) winner.showModal();
  lever.focus({preventScroll:true});
}
function launch() {
  if (lever.disabled) return;
  if ($("spinning").hidden) prepareReels();
  vibrate(36);
  drag = null;
  lever.disabled = true;
  handle.style.setProperty("--pull",1);
  launchTimer = setTimeout(spin,180);
}
lever.onpointerdown = e => {
  if (!e.isPrimary || e.button !== 0 || lever.disabled || drag) return;
  lever.setPointerCapture(e.pointerId);
  touchSpin = e.pointerType === "touch";
  drag = {id:e.pointerId, start:e.clientY, distance:handle.getBoundingClientRect().height, notch:0};
  handle.classList.add("dragging");
};
lever.onpointermove = lever.onpointerup = e => {
  if (e.pointerId !== drag?.id) return;
  const pull = Math.max(0,(e.clientY-drag.start)/drag.distance);
  if (pull >= .92) return launch();
  if (e.type === "pointerup") return resetHandle();
  // 每个刻度只震一次，避免手指在同一位置来回移动时连续震动。
  const notch = Math.floor(pull*4);
  if (notch > drag.notch) {
    drag.notch = notch;
    vibrate(9);
  }
  handle.style.setProperty("--pull",pull);
};
lever.onpointercancel = lever.onlostpointercapture = e => {
  if (e.pointerId === drag?.id) resetHandle();
};
// 键盘和辅助技术触发的点击也先演示下拉，普通点按不启动。
lever.onclick = e => { if (e.detail === 0 && !drag) launch(); };
lever.onkeydown = e => {
  if (e.key === "ArrowDown" && !drag) {
    e.preventDefault();
    launch();
  }
};
function spin() {
  resetHandle();
  winner.classList.replace("ready","rolling");
  $("spinTitle").textContent = demo ? "正在揭晓试抽号码…" : "正在揭晓圣诞幸运号…";
  const gentle = reduce && !snowy;
  const start = performance.now();
  function roll(now) {
    const elapsed = Math.max(0,now-start);
    let spinning = false;
    drums.forEach((drum,i) => {
      if (drum.parentElement.classList.contains("stopped")) return;
      const delay = gentle ? 0 : i*140;
      const stopAt = gentle ? 850+i*410 : 2150+i*750;
      const t = Math.max(0,elapsed-delay)/(stopAt-delay);
      if (t>=1) return stopDrum(drum,i);
      spinning = true;
      // 匀加速、巡航、减速，结束前轻微回弹。减少动态效果时缩短行程。
      const travel = gentle ? 3+i*2 : 21+i*10;
      const progress = t<.15 ? t*t/.3 : t<.55 ? t-.075 : .7-(1-t)**2/.9;
      const bounce = t>.88 && !gentle ? 3*Math.sin((t-.88)/.12*Math.PI) : 0;
      const angle = (progress/.7-1)*travel*30 + bounce;
      drum.style.transform = "rotateX("+angle+"deg)";
    });
    if (spinning) spinFrame = requestAnimationFrame(roll);
    else finish();
  }
  roll(start);
}
$("reveal").onclick = ready;
$("replay").onclick = ready;
$("skip").onclick = () => { vibrate(0); finish(); };
winner.onclose = () => {
  if (winner.open) return;
  vibrate(0);
  clearTimeout(launchTimer);
  resetHandle();
  cancelAnimationFrame(spinFrame);
  cancelAnimationFrame(confettiFrame);
  chime.pause();
  $("burst").width = 0;
};
