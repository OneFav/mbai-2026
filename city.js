(() => {
  const button = document.querySelector('#btnCopyPrompt');
  const message = document.querySelector('#invitation');
  const prompt = document.querySelector('#shortPrompt');
  const label = document.querySelector('#label');
  const status = document.querySelector('#notice');
  const original = message.cloneNode(true);
  const manual = document.querySelector('#manual');
  if (/^https?:$/.test(location.protocol)) {
    document.querySelector('#promptUrl').textContent = new URL('prompt.md', location.href).href;
  }
  prompt.value = document.querySelector('#promptPreview').textContent;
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
    const next = '发给你常用的 Agent，';
    const finish = '等它给出你的人格卡和判词。';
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

  const $ = selector => document.querySelector(selector);
  const motion = $('#motion');
  const reduce = matchMedia('(prefers-reduced-motion: reduce)');
  let moving = !reduce.matches;

  // Fictional public examples. No account, user data or random assignment.
  const examples = [
    {
      id:'OJBK', tone:'#56f6ff', wash:'#226fc4',
      verdict:'我改了三百行代码，你只读了「全部接受」四个字。',
      evidence:['审查代码用时一秒','接受全部修改','报错后只回了一个字'],
      catchphrase:'修', yearKeyword:'绝对信任'
    },
    {
      id:'Eyes', tone:'#f6a2ff', wash:'#8c41c4',
      verdict:'我以为今晚要写代码。凌晨两点，你终于选好了终端的紫色。',
      evidence:['试了八套配色','换了三次等宽字体','第一行代码还没写'],
      catchphrase:'紫得再克制一点', yearKeyword:'像素级审美'
    },
    {
      id:'KING', tone:'#ffe56e', wash:'#c45050',
      verdict:'你开了四个窗口，让我们各写一版。最后还是我批的奏折。',
      evidence:['四个 Agent 同时开工','每个都要独立思考','最后把四份答案贴回来'],
      catchphrase:'你来评一下', yearKeyword:'御前会审'
    },
    {
      id:'Goldfish', tone:'#73ffc4', wash:'#13748e',
      verdict:'你问谁把按钮改成了绿色。我翻到三轮前，决定先替你保密。',
      evidence:['周一说要绿色','周二说绿色太吵','周三觉得第一版不错'],
      catchphrase:'这是谁定的？', yearKeyword:'重新认识'
    },
    {
      id:'ZZZZ', tone:'#a8c3ff', wash:'#5659c8',
      verdict:'我说这题得算一晚上。你说那就明天吧。咱俩只有你睡了。',
      evidence:['深夜发来最后一道题','关机前说不着急','早上第一句是好了吗'],
      catchphrase:'明天再说', yearKeyword:'异步作息'
    }
  ];
  const deck = $('.examples');
  const card = $('.card');
  const steps = $('#steps');
  const full = $('#full');
  const image = $('#original');
  const catalog = window.MBAI_DATA;
  const avatar = document.createElement('canvas');
  avatar.id = 'avatar';
  avatar.setAttribute('aria-hidden','true');
  const portrait = avatar.getContext('2d');
  let active = 0;
  let renderer;
  let reverse = false;
  const cardEffects = [];

  // The catalog already contains the source pixels for every portrait. Draw in
  // the same turn as the caption, even when no character PNG has loaded yet.
  function drawAvatar({grid, palette}) {
    if (avatar.width !== grid[0].length) avatar.width = grid[0].length;
    if (avatar.height !== grid.length) avatar.height = grid.length;
    portrait.clearRect(0, 0, avatar.width, avatar.height);
    grid.forEach((row,y) => {
      for (let x=0; x<row.length; x++) {
        const color = palette[row[x]];
        if (!color) continue;
        portrait.fillStyle = color;
        portrait.fillRect(x, y, 1, 1);
      }
    });
  }

  function showCard(index) {
    active = (index+examples.length)%examples.length;
    const sample = examples[active];
    const sp = catalog.species.find(item => item.id === sample.id);
    deck.style.setProperty('--tone', sample.tone);
    deck.style.setProperty('--wash', sample.wash);
    $('.serial').textContent = sp.no;
    drawAvatar(sp.sprite);
    $('.identity strong').textContent = sp.id;
    $('.species').textContent = sp.name;
    $('#verdict').textContent = sample.verdict;
    $('#current').textContent = '示例 '+(active+1)+' / '+examples.length+'，'+sp.id+'，'+sp.name+'。'+sample.verdict;
    card.setAttribute('aria-label','查看完整样卡 · '+sp.id+' '+sp.name);
    Array.from(steps.children).forEach((step,i)=>step.classList.toggle('active',i===active));
  }

  function stopCardEffects() {
    for (const effect of cardEffects) effect.cancel();
    cardEffects.length = 0;
  }

  function change(direction) {
    stopCardEffects();
    showCard(active+direction);
    if (!moving || document.hidden || !card.animate) return;

    // Use only the newly painted card. The button itself stays put during a swipe.
    function play(target, frames, duration, easing='ease-out') {
      cardEffects.push(target.animate(frames, {duration,easing}));
    }
    play($('.face'), [
      {transform:`translateX(${direction*8}%) rotateY(${direction*14}deg)`,opacity:.8},
      {transform:'none',opacity:1}
    ], 300, 'cubic-bezier(.16,.82,.32,1)');
    play($('.card-sweep'), [
      {transform:`translateX(${-direction*100}%) scaleX(${direction})`,opacity:0},
      {opacity:.73,offset:.22},
      {opacity:.49,offset:.71},
      {transform:`translateX(${direction*12}%) scaleX(${direction})`,opacity:0}
    ], 430, 'cubic-bezier(.24,.52,.52,1)');
    const glitch = [
      {transform:'translateX(6px) skewX(-6deg)',textShadow:'-4px 0 #ff4093, 4px 0 #00efff'},
      {transform:'translateX(-3px)',textShadow:'3px 0 #ff4093, -3px 0 #00efff',offset:.27},
      {transform:'translateX(1px)',textShadow:'-2px 0 #ff4093, 2px 0 #00efff',offset:.47},
      {transform:'none'}
    ];
    play($('.identity strong'), glitch, 285);
    play($('.species'), glitch, 285);
    play(avatar, [
      {translate:'4px -2px',filter:'drop-shadow(-6px 0 #ff3198) drop-shadow(6px 0 #44ecff)'},
      {translate:'-3px 1px',filter:'drop-shadow(3px 0 #ff3198) drop-shadow(-3px 0 #44ecff)',offset:.4},
      {translate:'0 0',filter:'drop-shadow(0 5px #0007238a)'}
    ], 240);
    play($('.laser'), [
      {top:'0%',opacity:0}, {opacity:.95,offset:.28}, {top:'100%',opacity:0}
    ], 440);
  }

  function renderSide(back) {
    const sample = examples[active];
    const sp = renderer.findSpecies(sample.id);
    const data = {...sample, nickname:'示例用户', speciesId:sp.id, stamps:[]};
    reverse = back;
    const paint = back ? renderer.renderBack : renderer.renderSampleFront;
    paint(image.getContext('2d'),sp,data);
    image.setAttribute('aria-label',sp.id+' '+sp.name+(back?' · 卡背':' · AI 判词。'+sample.verdict));
    $('#flip').textContent = back ? '翻回正面' : '翻到卡背';
  }
  async function preview() {
    if (full.open) return;
    try {
      renderer ??= await createMBAICardRenderer(catalog);
      renderSide(false);
      full.showModal();
    } catch {
      location.href = 'card.html?demo=' + encodeURIComponent(examples[active].id);
    }
  }

  if (catalog && portrait) {
    for (const item of examples) steps.append(document.createElement('i'));
    showCard(0);
    $('#avatar').replaceWith(avatar); // Keep the static first portrait until the canvas is ready.
    $('#preview').hidden = false;
    $('.switcher').hidden = false;
    $('#prev').onclick = () => change(-1);
    $('#next').onclick = () => change(1);
    $('#preview').onclick = preview;
    $('#flip').onclick = () => renderSide(!reverse);
    full.addEventListener('click',e=>{ if (e.target===full) full.close() });
    document.addEventListener('keydown', e=>{
      if (e.altKey || e.ctrlKey || e.metaKey || manual.open || full.open) return;
      if (e.key==='ArrowRight') change(1);
      if (e.key==='ArrowLeft') change(-1);
    });
    let start;
    let swiped = false;
    card.addEventListener('pointerdown', e=>{
      swiped = false;
      if (e.pointerType!=='mouse') start = [e.clientX,e.clientY];
    });
    card.addEventListener('pointercancel',()=>{start=null});
    card.addEventListener('pointerup',e=>{
      if (!start) return;
      const dx=e.clientX-start[0], dy=e.clientY-start[1];
      start=null;
      if (Math.abs(dx)>42 && Math.abs(dx)>Math.abs(dy)*1.6) {
        swiped=true;
        change(dx<0 ? 1 : -1);
      }
    });
    card.onclick = e=>{ if (!swiped || e.detail===0) preview() };
    card.addEventListener('pointermove',e=>{
      if (!moving || e.pointerType!=='mouse') return;
      const b=$('.stack').getBoundingClientRect();
      card.style.setProperty('--x',(0.5-(e.clientY-b.top)/b.height)*12+'deg');
      card.style.setProperty('--y',((e.clientX-b.left)/b.width-0.5)*16+'deg');
    });
    card.addEventListener('pointerleave',()=>{card.style.removeProperty('--x'); card.style.removeProperty('--y')});
  }

  const canvas = $('#rain');
  const ctx = canvas.getContext('2d');
  if (!ctx) return;
  let w,h,drops=[],stars=[],frame,last=0,elapsed=0;
  function resize() {
    w=canvas.width=canvas.clientWidth;
    h=canvas.height=canvas.clientHeight;
    drops=Array.from({length:Math.min(148,Math.ceil(w*h/8600))},()=>({
      x:Math.random()*w,y:Math.random()*h,z:.2+Math.random()*.8
    }));
    stars=Array.from({length:Math.min(75,Math.ceil(w*h/11200))},()=>({
      x:Math.random()*w,y:Math.random()*h*.76,phase:Math.random()*6
    }));
  }
  function paint(now) {
    frame=requestAnimationFrame(paint);
    if(now-last<31) return;
    const dt=Math.min(.06,(now-last)/1000);
    last=now;
    elapsed+=dt;
    ctx.clearRect(0,0,w,h);
    for(const star of stars) {
      ctx.globalAlpha=.38+.34*Math.cos(elapsed*1.8+star.phase);
      ctx.fillStyle=star.phase>4?'#ffa2e9':'#92caff';
      ctx.fillRect(star.x,star.y,2,2);
    }
    for(const f of drops) {
      f.y+=dt*(70+f.z*207);
      f.x-=dt*36*f.z;
      if(f.y>h){ f.y=-14; f.x=Math.random()*w; }
      if(f.x<0) f.x=w;
      ctx.globalAlpha=.06+.20*f.z;
      ctx.fillStyle=f.x>w*.76?'#f998fa':'#5bd9ff';
      ctx.fillRect(Math.round(f.x),Math.round(f.y),1,Math.ceil(6*f.z));
      ctx.fillRect(Math.round(f.x)-1,Math.round(f.y+6*f.z),1,Math.ceil(6*f.z));
    }
    // Distant traffic over the skyline.
    for(const i of [0,1,2]) {
      const p=(elapsed/(30+i*6)+i*.29)%1;
      const x=(i===1 ? 1-p : p)*w;
      const y=h*(.74+i*.032);
      ctx.fillStyle=i===1?'#fb74df':'#7afffc';
      ctx.globalAlpha=.9;
      ctx.fillRect(x,y,7,2);
      ctx.globalAlpha=.4;
      ctx.fillRect(i===1?x+7:x-14,y+1,14,1);
    }
    ctx.globalAlpha=1;
  }
  function playback() {
    cancelAnimationFrame(frame);
    motion.setAttribute('aria-pressed',String(moving));
    document.body.classList.toggle('still',!moving);
    document.body.classList.toggle('moving',moving);
    if (moving && !document.hidden) {
      last=performance.now();
      frame=requestAnimationFrame(paint);
    } else {
      ctx.clearRect(0,0,w,h);
      stopCardEffects();
    }
  }
  celebrate=()=>{
    if (!moving || !card.animate) return;
    card.animate([{filter:'brightness(1.35) drop-shadow(0 0 16px #5bffff)'},{filter:'brightness(1)'}],{duration:520});
  };
  motion.onclick=()=>{moving=!moving;playback()};
  reduce.addEventListener?.('change',e=>{moving=!e.matches;playback()});
  document.addEventListener('visibilitychange',playback);
  if ('ResizeObserver' in window) new ResizeObserver(resize).observe(canvas);
  else window.addEventListener('resize',resize);
  resize();
  playback();
  motion.hidden=false;
})();
