'use strict';

// Five reference points describe a continuous 0–100 preview, not selectable answers.
const axes = ['scaling', 'memory', 'abstract', 'survival', 'independence'];

function parseQuestions(text) {
  const sections = text.split(/^## +/m).filter(part => /^\d+ · /.test(part));
  if (sections.length !== axes.length) throw Error('题目数量有误');
  return sections.map((part, index) => {
    const [head, title, hint, ...rows] = part.split(/\r?\n/).map(s => s.trim()).filter(Boolean);
    const [num, name, key] = head.split(' · ');
    if (axes[index] !== key || !name || !title || !hint || rows.length !== 5) throw Error('请检查题目 ' + num);
    const levels = rows.map((line, i) => {
      const match = line.match(/^- (\d+) \| ([^|]+) \| (.+)$/);
      if (!match || Number(match[1]) !== i * 25) throw Error('请检查第 ' + num + ' 题的刻度');
      return {score:Number(match[1]), label:match[2], text:match[3]};
    });
    return {num, name, key, question:title.replaceAll('**',''), hint, levels};
  });
}

// Draw on the character's native grid so the little LEDs stay crisp on mobile.
// The mood is the health of the current trait, never an aggregate of the scores.
const moods = ['dizzy', 'worried', 'curious', 'happy', 'delighted'];

function drawOwl(canvas, sprite, health) {
  const ctx = canvas.getContext('2d');
  const ink = sprite.palette.A;
  canvas.dataset.mood = moods[health];
  ctx.clearRect(0, 0, 48, 48);
  function pixels(rows, left, top, colors) {
    rows.forEach((row, y) => {
      for (let x=0; x<row.length; x++) {
        const color = colors[row[x]];
        if (!color) continue;
        ctx.fillStyle = color;
        ctx.fillRect(left+x, top+y, 1, 1);
      }
    });
  }
  pixels(sprite.grid, 0, 0, sprite.palette);
  if (health === 2) return; // Eyes' original inquisitive expression.
  const led = {w:'#fff9e9', r:'#ff5169', p:'#ff85b1', c:'#65efff', g:'#86ffc4', y:'#ffe053'};
  for (const cx of [14, 33]) {
    const right = cx > 24;
    ctx.fillStyle = ink;
    // Clear the inside of the lenses, keeping the two-tone metal rims.
    [5,7,9,9,9,9,9,9,9,7,5].forEach((w, i) => {
      ctx.fillRect(cx - (w-1)/2, 15+i, w, 1);
    });
    if (health === 0) {
      pixels(['rw...wr','rww.wwr','.rwwwr.','..rwr..','.rwwwr.','rww.wwr','rw...wr'], cx-3, 17, led);
    } else if (health === 1) {
      const brow = ['.....ww','...wwww','.wwww..','www....'];
      pixels(right ? brow.map(row => [...row].reverse().join('')) : brow, cx-3, 16, led);
      pixels(['.ww.','cccc','cccc','.cc.'], cx-2, 20, led);
    } else if (health === 3) {
      pixels(['...www...','..wwwww..','.www.www.','www...www','gg.....gg'], cx-4, 17, led);
    } else {
      pixels(['.ppp.ppp.','pwwpppwwp','pwpppppwp','ppppppppp','.ppppppp.','..rpppr..','...rpr...','....r....'], cx-4, 16, led);
    }
    if (health >= 3) pixels(['pp.pp','rr.rr'], right ? 34 : 9, 28, led);
  }
  if (health === 0) {
    const bolt = ['...yy','..yy.','.yy..','yyyyy','..yy.','.yy..','.y...'];
    pixels(bolt, 0, 7, led);
    pixels(bolt, 43, 11, led);
    pixels(['rrr','rrr','rrr','...','rrr'], 23, 0, led);
  } else if (health === 1) {
    pixels(['..c..','..c..','.ccc.','.cwc.','ccwwc','ccccc','.ccc.'], 42, 8, led);
  } else if (health === 4) {
    const star = ['...g...','...g...','..gwg..','ggwwwgg','..gwg..','...g...','...g...'];
    pixels(star, 10, 0, led);
    pixels(star, 41, 29, led);
    pixels(['.y.','ywy','.y.'], 33, 3, led);
    pixels(['.y.','ywy','.y.'], 0, 24, led);
  }
}

function enablePreview(questions) {
  const $ = selector => document.querySelector(selector);
  const {layout, species} = window.MBAI_DATA;
  const owl = species.find(sp => sp.id === 'Eyes').sprite;
  const range = $('#energy');
  const root = document.documentElement;
  const tabs = [...document.querySelectorAll('.metrics button')];
  const reduce = matchMedia('(prefers-reduced-motion: reduce)');
  // Confined to this tab. The preview never writes any ratings to a card, URL or storage.
  const positions = questions.map(() => 50);
  let selected = 0;
  let lastBand;
  let motion = [];

  function stopEffects() {
    motion.forEach(animation => animation.cancel());
    motion = [];
  }

  function switchEffect() {
    stopEffects();
    if (reduce.matches || !Element.prototype.animate) return;
    function play(selector, frames, duration) {
      motion.push($(selector).animate(frames, {duration, easing:'ease-out'}));
    }
    play('.scan', [
      {transform:'translateX(-100%)', opacity:0},
      {opacity:.7, offset:.23},
      {transform:'translateX(0)', opacity:0}
    ], 400);
    play('.reading', [
      {transform:'translateX(6px) skew(-6deg)', textShadow:'-4px 0 #ff4093, 4px 0 #00efff'},
      {transform:'translateX(-3px)', textShadow:'3px 0 #ff4093, -3px 0 #00efff', offset:.27},
      {transform:'translateX(1px)', textShadow:'-2px 0 #ff4093, 2px 0 #00efff', offset:.47},
      {transform:'none', textShadow:'none'}
    ], 285);
    play('.beam', [{top:'10%',opacity:0},{opacity:.95,offset:.28},{top:'88%',opacity:0}], 440);
    play('.owl', [
      {transform:'translate(3px,-2px)',filter:'drop-shadow(-5px 0 #ff3198) drop-shadow(5px 0 #44ecff)'},
      {transform:'translate(-2px,1px)',filter:'drop-shadow(2px 0 #ff3198)',offset:.44},
      {transform:'none'}
    ], 240);
    play('.charge', [{filter:'brightness(1.35)'},{filter:'brightness(1)'}], 240);
  }

  function setEnergy(value, animate=true) {
    const q = questions[selected];
    const {band, health, color} = mbaiEnergy(layout.energy, q.key, value);
    const level = q.levels[band];
    positions[selected] = value;
    if (range.valueAsNumber !== value) range.valueAsNumber = value;
    $('#points').textContent = value;
    root.style.setProperty('--power', value + '%');
    range.setAttribute('aria-valuetext', value + ' 分，' + level.label);
    if (band === lastBand) return;
    lastBand = band;
    root.style.setProperty('--energy',color);
    drawOwl($('.owl'), owl, health);
    $('#band').textContent = level.label;
    $('#meaning').textContent = level.text;
    ticks.forEach((button, i) => button.classList.toggle('near', i === band));
    if (animate) switchEffect();
  }

  function select(index, animate=true) {
    selected = (index + questions.length) % questions.length;
    const q = questions[selected];
    tabs.forEach(button => button.setAttribute('aria-pressed',String(button.dataset.key === q.key)));
    $('#number').textContent = q.num;
    $('#subject').textContent = q.name;
    $('#question').textContent = q.question;
    $('#hint').textContent = q.hint;
    lastBand = undefined;
    setEnergy(positions[selected], animate);
  }

  const ticks = questions[0].levels.map(({score}) => {
    const button = document.createElement('button');
    button.type = 'button';
    button.textContent = score;
    button.setAttribute('aria-label', '预览 ' + score + ' 分');
    button.addEventListener('click', () => setEnergy(score));
    $('#ticks').append(button);
    return button;
  });
  range.addEventListener('input', () => setEnergy(range.valueAsNumber));
  tabs.forEach((button,i) => button.addEventListener('click', () => select(i)));
  $('#prev').addEventListener('click', () => select(selected - 1));
  $('#next').addEventListener('click', () => select(selected + 1));
  reduce.addEventListener?.('change', stopEffects);
  select(0, false);
  $('#loading').hidden = true;
  $('.console').hidden = false;
}

async function loadQuestions() {
  const response = await fetch('questionnaire.md?v=4', {cache:'no-cache'});
  if (!response.ok) throw Error('问卷暂未加载');
  enablePreview(parseQuestions(await response.text()));
}

if (typeof document !== 'undefined') {
  loadQuestions().catch(error => {
    document.querySelector('#loading').firstChild.textContent = '未能载入能量条，请直接查看问卷。 ';
    console.warn(error.message);
  });
}
