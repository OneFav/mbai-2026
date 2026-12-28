(() => {
  const button = document.querySelector('#btnCopyPrompt');
  const message = document.querySelector('#invitation');
  const prompt = document.querySelector('#shortPrompt');
  const label = document.querySelector('#label');
  const status = document.querySelector('#notice');
  const original = message.cloneNode(true);
  const manual = document.querySelector('dialog');
  const url = /^https?:$/.test(location.protocol)
    ? new URL('prompt.md', location.href).href
    : 'https://onefav.github.io/mbai-2026/prompt.md';
  prompt.value = '按链接生成并发我年终报告页和卡面PNG ' + url;
  let copiedTimer;
  let celebrate = () => {};

  function showManualCopy() {
    manual.showModal();
    prompt.focus();
    prompt.select();
  }

  // Only write the invitation to the clipboard. Nothing is sent from this page.
  async function copy() {
    try {
      await navigator.clipboard.writeText(prompt.value);
    } catch {
      const field = prompt.cloneNode();
      field.value = prompt.value;
      field.className = 'sr';
      field.setAttribute('readonly','');
      field.style.position = 'fixed';
      field.style.top = '0';
      document.body.append(field);
      let ok = false;
      try {
        field.focus({preventScroll:true});
        field.select();
        field.setSelectionRange(0,field.value.length);
        ok = document.execCommand('copy');
      } catch { /* A manual copy is still possible. */ }
      field.remove();
      button.focus({preventScroll: true});
      if (!ok) {
        showManualCopy();
        return;
      }
    }

    clearTimeout(copiedTimer);
    button.classList.add('copied');
    label.textContent = '已复制';
    const next = '粘贴到你和 AI 的对话里，';
    const finish = '发出去就好。';
    message.replaceChildren(next,document.createElement('br'),finish);
    status.textContent = '已复制提示词和链接。' + next + finish;
    copiedTimer = setTimeout(() => {
      button.classList.remove('copied');
      label.textContent = '复制提示词';
      message.replaceChildren(...original.cloneNode(true).childNodes);
      status.textContent = '';
    }, 5200);
    celebrate();
  }

  button.addEventListener('click', copy);
  button.hidden = false;
  prompt.addEventListener('click', () => prompt.select());

  const motion = document.querySelector('#motion');
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  const canvas = document.querySelector('#sky');
  const ctx = canvas.getContext('2d');
  if (!ctx) return;
  const town = document.querySelector('#town');
  const mail = document.querySelector('.mail');
  const heart = new Image();
  heart.src = 'assets/heart.png';
  const random = (low,high) => low + Math.random() * (high-low);
  let w, h, stars, snow, cat, chimney, lamp;
  let moving = !reduced.matches;
  let frame, last = 0, t = 0, meteor, nextMeteor = 1.9, wind = 0;
  let sparks = [];
  let greeting = -2;

  function resize() {
    w = canvas.width = canvas.clientWidth;
    h = canvas.height = canvas.clientHeight;
    ctx.imageSmoothingEnabled = false;
    stars = Array.from({length: Math.round(w*h/11500) + 22}, () => ({
      x: Math.random()*w, y: Math.random()*h*.57, freq: random(.7,2.1),
      phase: random(0,6.28), gold: Math.random() < .24, size: Math.random() < .12 ? 3 : 1
    }));
    snow = Array.from({length: Math.min(215,Math.round(w*h/8250) + 17)}, () => ({
      x: Math.random()*w, y: Math.random()*h, depth: Math.random()**2, drift: random(0,6.28)
    }));

    // Anchor the little details to the picture after object-fit cropping.
    if (!town.naturalWidth) return;
    const box = town.getBoundingClientRect();
    const mobile = town.naturalWidth < town.naturalHeight;
    const scale = Math.max(box.width / town.naturalWidth, box.height / town.naturalHeight);
    const fill = getComputedStyle(town).objectFit === 'fill';
    const aw = fill ? box.width : town.naturalWidth * scale;
    const ah = fill ? box.height : town.naturalHeight * scale;
    const top = box.top - canvas.getBoundingClientRect().top + (box.height-ah) * (mobile ? .89 : .72);
    const point = (x,y) => ({x: w/2+(x-.5)*aw, y: top+y*ah});
    cat = mobile ? point(.745,.88) : point(.769,.758);
    chimney = mobile ? point(.053,.706) : point(.066,.213);
    lamp = mobile ? point(.253,.891) : point(.221,.784);
  }

  const round = Math.round;
  function square(x,y,size,color) {
    ctx.fillStyle = color;
    ctx.fillRect(round(x),round(y),size,size);
  }

  function glimmer(x,y,r,color) {
    ctx.fillStyle = color;
    ctx.fillRect(round(x)-r,round(y),r*2+1,1);
    ctx.fillRect(round(x),round(y)-r-1,1,r*2+3);
    square(x,y,1,'#fffbe6');
  }

  function starlight(dt) {
    for (const star of stars) {
      const wave = .5 + .5*Math.sin(star.freq*t + star.phase);
      ctx.globalAlpha = .18 + wave*.65;
      const ink = star.gold ? '#ffe3a1' : '#cbdcff';
      if (star.size > 1 && wave > .62) glimmer(star.x,star.y,round(wave*3),ink);
      else square(star.x,star.y,wave>.78 ? 2 : 1,ink);
    }
    if (t > nextMeteor) {
      meteor = {x: w * random(.27,.9), y: h * random(.04,.19), age: 0};
      nextMeteor = t + random(6.5,12.5);
    }
    if (!meteor) return;
    meteor.age += dt;
    if (meteor.age > 1) { meteor = null; return }
    const x = meteor.x - meteor.age * Math.min(245,w*.29);
    const y = meteor.y + meteor.age * Math.min(107,w*.135);
    const strength = Math.sin(Math.PI * meteor.age);
    for (let j=0;j<34;j++) {
      ctx.globalAlpha = strength * (1-j/34) ** 2;
      square(x+j*2,y-round(j*.88),j<2?3:2,'#ffe5a3');
    }
    ctx.globalAlpha = strength;
    glimmer(x,y,2,'#fff5d9');
  }

  function village() {
    if (!lamp) return;
    // Warm lamplight and small puffs from the chimney.
    ctx.globalAlpha = .18 + .055*Math.cos(3*t) + .03*Math.cos(5*t);
    const size = Math.min(w*.059,56);
    const glow = ctx.createRadialGradient(lamp.x,lamp.y,1,lamp.x,lamp.y,size);
    glow.addColorStop(0,'#ffb436');
    glow.addColorStop(1,'#ff964400');
    square(lamp.x-size,lamp.y-size,size*2,glow);
    for (let i=0;i<6;i++) {
      const phase = (t/6+i/6)%1;
      const x = chimney.x + phase * (30+10*Math.sin(t*1.7-phase*7));
      const y = chimney.y - phase*Math.min(h*.127,120);
      const width = Math.min(w*.031,34) * (.55 + phase*1.48);
      ctx.globalAlpha = Math.sin(phase*Math.PI) * .094;
      ctx.fillStyle = '#dacdff';
      for(let j=-2;j<=2;j++) {
        const len = width * (1-Math.abs(j)*.22);
        ctx.fillRect(round(x-len/2),round(y+j*width*.14),round(len),Math.ceil(width*.14));
      }
    }
    const age = t - greeting;
    if (age >= 0 && age < 1.75 && heart.naturalWidth) {
      const u = age/1.75;
      const px = Math.min(3,Math.max(2,round(w/470)));
      ctx.globalAlpha = Math.min(1,u*10,(1-u)*4);
      ctx.drawImage(heart,round(cat.x-4.5*px + Math.sin(u*6.28)*4),
        round(cat.y-10*px - u*29),9*px,8*px);
    }
  }

  function snowfall(dt) {
    wind *= .96;
    for (const f of snow) {
      f.x += (Math.sin(f.drift+t*.9)*9-5+wind)*(f.depth+.6)*dt;
      f.y += (11+f.depth*31)*dt;
      if(f.y>h) {f.y=-4; f.x=Math.random()*w}
      if(f.x<0) f.x+=w;
      if(f.x>w) f.x-=w;
      const center = Math.abs(f.x/w-.5)<.25 && f.y>h*.16 && f.y<h*.6;
      ctx.globalAlpha = (.34+f.depth*.53)*(center ? .47 : 1);
      square(f.x,f.y,round(1+f.depth*(w<650?2:3)),'#fff9fd');
    }
  }

  function sparkles(dt) {
    for (const f of sparks) {
      f.life -= dt;
      if (f.life <= 0) continue;
      f.y += f.vy*dt;
      f.x += f.vx*dt;
      f.vy += 84*dt;
      ctx.globalAlpha = Math.min(1,f.life*1.6);
      glimmer(f.x,f.y,f.r,f.color);
    }
    if (sparks.length) sparks = sparks.filter(f=>f.life>0);
  }

  function tick(now) {
    frame = requestAnimationFrame(tick);
    if (now-last < 1000/32) return;
    const dt = Math.min(.064,(now-last)/1000);
    last = now;
    t += dt;
    ctx.clearRect(0,0,w,h);
    starlight(dt);
    village();
    snowfall(dt);
    sparkles(dt);
    ctx.globalAlpha = 1;
  }

  function play() {
    cancelAnimationFrame(frame);
    motion.setAttribute('aria-pressed',String(moving));
    document.body.classList.toggle('still',!moving);
    document.body.classList.toggle('moving',moving);
    if (moving && !document.hidden) {
      last = performance.now();
      frame = requestAnimationFrame(tick);
    } else {
      ctx.clearRect(0,0,w,h);
      sparks.length = 0;
    }
  }

  celebrate = () => {
    if (!moving) return;
    const rect = mail.getBoundingClientRect();
    const bounds = canvas.getBoundingClientRect();
    const x = rect.left + rect.width/2, y = rect.top - bounds.top + rect.height/2;
    sparks = Array.from({length: 25}, () => {
      const a = random(0,Math.PI*2), v = random(58,149);
      return {x: x + Math.cos(a)*rect.width*.35, y: y + Math.sin(a)*rect.height*.43,
        vx: Math.cos(a)*v, vy: Math.sin(a)*v*.66-56, r: round(random(1,3)),
        color: Math.random()<.73 ? '#ffd673' : '#fff9e3', life: random(.58,1.4)};
    });
    greeting = t + .33;
  };

  document.addEventListener('pointermove',e=>{
    if (moving && e.pointerType==='mouse') wind = Math.max(-29,Math.min(29,wind+e.movementX*.04));
  },{passive:true});
  document.addEventListener('pointerdown',e=>{
    if (!moving || !cat) return;
    const y = e.clientY - canvas.getBoundingClientRect().top;
    if (Math.abs(e.clientX-cat.x)<Math.min(w*.057,58) &&
        y>=cat.y-6 && y<=cat.y+h*.17) greeting=t;
  },{passive:true});
  motion.addEventListener('click',()=>{moving=!moving; play()});
  reduced.addEventListener?.('change',e=>{moving=!e.matches; play()});
  document.addEventListener('visibilitychange',play);
  town.addEventListener('load',resize);
  if ('ResizeObserver' in window) new ResizeObserver(resize).observe(canvas);
  else window.addEventListener('resize',resize);
  resize();
  play();
  motion.hidden = false;
})();
