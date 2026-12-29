// Run with node --test tests/test_scores.cjs, without browser dependencies.
const {test} = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const read = file => fs.readFileSync(path.join(__dirname, '..', file), 'utf8');
const context = {window:{}};
vm.runInNewContext(read('data/species.js'),context);
vm.runInNewContext(read('card-renderer.js'),context);
const validate = context.requireMBAIStats;
const keys = ['scaling','memory','abstract','survival','independence'];
const ratings = {scaling:32,memory:96,abstract:19,survival:87,independence:62};

test('questionnaire order and public catalog', () => {
  const questions = read('questionnaire.md').split(/^## +/m).filter(s=>/^\d+ · /.test(s));
  assert.deepEqual(questions.map(q=>q.split('\n')[0].split(' · ')[2]), keys);
  const names = ['躺平度','显存健康','抽象指数','存活概率','独立水平'];
  assert.deepEqual(questions.map(q=>q.split(' · ')[1]),names);
  const metrics = JSON.parse(vm.runInNewContext('JSON.stringify(MBAI_METRICS)',context));
  assert.deepEqual(metrics.map(row=>row[1]),names);
  assert.deepEqual(metrics.map(row=>row[2]),keys);
  assert.deepEqual([...read('questionnaire.html').matchAll(/data-key="([^"]+)".*?<\/svg>([^<]+)/g)]
    .map(m=>m.slice(1)),keys.map((key,i)=>[key,names[i]]));
  for (const question of questions) {
    assert.deepEqual([...question.matchAll(/^- (\d+) \| /gm)].map(m => Number(m[1])),[0,25,50,75,100]);
  }
  assert.equal(JSON.stringify(context.window.MBAI_DATA), JSON.stringify(JSON.parse(read('data/species.json'))));
  assert.equal(context.window.MBAI_DATA.species.length,20);
  for (const s of context.window.MBAI_DATA.species) {
    assert.ok(!('stats' in s || 'defaultStats' in s || 'defaultSurvivalNote' in s));
  }
});

test('invalid and omitted ratings fail even with a demo flag', () => {
  for (const stats of [null,undefined,[],{},'12']) {
    assert.throws(()=>validate({stats,demo:true}),/stats/);
  }
  for (const key of keys) {
    const stats = {...ratings};
    delete stats[key];
    assert.throws(()=>validate({stats}),new RegExp('stats[.]'+key));
    for (const value of [-1,101,1.5,'2',false,null,NaN,Infinity]) {
      assert.throws(()=>validate({stats:{...stats,[key]:value}}),new RegExp('stats[.]'+key));
    }
  }
});

test('scores, including zero and ties, do not depend on the species', () => {
  for (const {id} of context.window.MBAI_DATA.species) {
    for (const stats of [ratings,Object.fromEntries(keys.map(k=>[k,50]))]) {
      assert.deepEqual({...validate({speciesId:id,stats:{...stats,privateNote:"omit"}})},stats);
    }
  }
});

test('each slider covers all 101 values and all five descriptions', () => {
  const ui = {};
  vm.runInNewContext(read('questionnaire.js'),ui);
  const questions = ui.parseQuestions(read('questionnaire.md'));
  assert.equal(questions.length,5);
  for (const {key,levels} of questions) {
    const labels = new Set();
    const reverse = key === 'scaling' || key === 'abstract';
    const colors = ['#ff5264','#ff754a','#ffac3f','#adf461','#41f49a'];
    if (reverse) colors.reverse();
    for (let i=0;i<=100;i++) {
      const {band,health,color} = context.mbaiEnergy(context.window.MBAI_DATA.layout.energy,key,i);
      assert.equal(health,reverse ? 4-band : band);
      const level = levels[band];
      assert.ok(Math.abs(level.score-i) <= 12);
      assert.equal(color,colors[band]);
      assert.ok(level.text && level.label);
      labels.add(level.label);
    }
    assert.equal(labels.size,5);
  }
});

test('card markers follow the exact score and unrated cards stay empty', () => {
  const rules = context.window.MBAI_DATA.layout.energy;
  const fills = [];
  const ctx = {fillRect(x,y,w,h) { fills.push({x,y,w,h,color:this.fillStyle}); }};
  for (const key of keys) {
    for (let v=0;v<=100;v++) {
      fills.length = 0;
      const {color} = context.mbaiEnergy(rules,key,v);
      context.drawMBAIEnergy(ctx,476,v,color);
      const marker = fills.find(r => r.color === '#ffffff');
      assert.equal(marker.x + marker.w/2,290 + Math.round(447 * v / 100));
      const cells = fills.filter(r => r.color === color && r.h === 30);
      assert.equal(cells.length,Math.ceil(v / 4));
      assert.ok(cells.every(r => r.x+r.w <= marker.x+marker.w/2));
    }
  }
  fills.length = 0;
  context.drawMBAIEnergy(ctx,476,undefined,null);
  assert.ok(!fills.some(r => r.color === '#ffffff' || rules.palette.includes(r.color)));
});

test('the owl has a distinct face in each health band', () => {
  const ui = {};
  vm.runInNewContext(read('questionnaire.js'),ui);
  const owl = context.window.MBAI_DATA.species.find(sp => sp.id === 'Eyes').sprite;
  const eyes = new Set();
  const faces = [];
  for (let h=0; h<5; h++) {
    const iris = {};
    const ctx = {clearRect(){},fillRect(x,y,w) {
      if (y<15 || y>25) return;
      for (let i=x; i<x+w; i++) if (i>=10 && i<=18) iris[i+','+y]=this.fillStyle;
    }};
    const canvas = {dataset:{},getContext(){return ctx;}};
    ui.drawOwl(canvas,owl,h);
    eyes.add(JSON.stringify(iris));
    faces.push(canvas.dataset.mood);
  }
  assert.equal(eyes.size,5);
  assert.deepEqual(faces,['dizzy','worried','curious','happy','delighted']);
});

function homeCarousel(reducedMotion) {
  const data = context.window.MBAI_DATA;
  const nodes = new Map();
  const effects = new Map();
  const pixels = new Array(48*48);
  const portrait = {
    clearRect() { pixels.fill(undefined); },
    fillRect(x,y,w,h) {
      for (let j=y; j<y+h; j++) pixels.fill(this.fillStyle, j*48+x, j*48+x+w);
    }
  };
  function element(tag) {
    return {
      children:[], style:{setProperty(){}}, classList:{toggle(){}},
      addEventListener(){}, setAttribute(){}, cloneNode(){return element(tag);},
      append(child){this.children.push(child);},
      replaceWith(node){nodes.set(tag,node);},
      getContext(){return tag === 'canvas' ? portrait : {clearRect(){}};},
      animate(frames) {
        assert.ok(!effects.has(tag), 'Old animation still running on '+tag);
        effects.set(tag,frames);
        return {cancel(){effects.delete(tag);}};
      },
      set src(url){assert.fail('Unexpected portrait request: '+url);}
    };
  }
  function select(selector) {
    if (!nodes.has(selector)) nodes.set(selector,element(selector));
    return nodes.get(selector);
  }
  const document = {querySelector:select,createElement:element,addEventListener(){},body:element('body')};
  vm.runInNewContext(read('city.js'),{
    document, window:{MBAI_DATA:data,addEventListener(){}}, location:{protocol:'file:'},
    matchMedia:()=>({matches:reducedMotion}), performance, requestAnimationFrame(){},cancelAnimationFrame(){}
  });
  function check(id) {
    const {sprite, name, no} = data.species.find(s => s.id === id);
    assert.equal(select('.identity strong').textContent,id);
    assert.equal(select('.species').textContent,name);
    assert.equal(select('.serial').textContent,no);
    assert.equal(select('#avatar').getContext('2d'),portrait);
    assert.deepEqual(pixels,Array.from(sprite.grid.join(''),key=>sprite.palette[key]),id);
  }
  return {select,check,effects};
}

test('home carousel paints the matching pixels synchronously without any image loads', () => {
  const {select,check,effects} = homeCarousel(true);
  check('OJBK');
  // No event loop turn or image decode between clicks, including both wraparounds.
  for (const id of ['Eyes','KING','Goldfish','ZZZZ','OJBK']) {
    select('#next').onclick();
    check(id);
  }
  select('#prev').onclick();
  check('ZZZZ');
  assert.equal(effects.size,0);
});

test('changing direction interrupts the previous scan and turning motion off cancels it', () => {
  const {select,check,effects} = homeCarousel(false);
  assert.equal(effects.size,0);
  select('#next').onclick();
  check('Eyes');
  assert.match(effects.get('.card-sweep')[0].transform,/scaleX\(1\)/);
  select('#prev').onclick();
  check('OJBK');
  assert.match(effects.get('.card-sweep')[0].transform,/scaleX\(-1\)/);
  select('#motion').onclick();
  assert.equal(effects.size,0);
  select('#prev').onclick();
  check('ZZZZ');
  assert.equal(effects.size,0);
});

test('legacy intimacy cannot be used as a new rating or sent with old front details', () => {
  const legacy = {scaling:42,memory:66,abstract:44,intimacy:98,survival:72};
  assert.throws(()=>validate({stats:legacy}),/旧版/);
  const ui = {};
  vm.runInNewContext(read('card-fields.js'),ui);
  const exposed = ui.shareableCardFields({stats:ratings,verdict:'一句话',speciesId:'Eyes',
    nickname:'private',cardQuote:'private',evidence:['private'],yearKeyword:'private',inscription:'private'});
  assert.deepEqual(Object.keys(exposed).sort(),['speciesId','stats','verdict']);
});

test('only the back shows stamps, with no heading or empty slot, with and without a note', async () => {
  const data = context.window.MBAI_DATA;
  const api = {Image:class { async decode(){} }};
  vm.runInNewContext(read('card-renderer.js'),api);
  const renderer = await api.createMBAICardRenderer(data);
  const sp = renderer.findSpecies('Eyes');
  const texts = [];
  const ctx = {
    fillText(value) { texts.push(value); },
    measureText(value) { return {width:value.length * 30}; },
    save(){}, restore(){}, fillRect(){}, strokeRect(){}, drawImage(){},
    scale(){}, translate(){}, rotate(){}, createLinearGradient(){return {addColorStop(){}};}
  };
  const stamps = ['ATM-er','unknown','ATM-er','Prompt炼丹师','Token焚化炉'];
  renderer.renderFront(ctx, sp, {stats:ratings,stamps,nickname:'private',cardQuote:'private',evidence:['private']});
  assert.doesNotMatch(texts.join(''),/private|ATM-er|印章|证供/);
  for (const inscription of ['', '写给你的题字']) {
    for (const [ids,expected] of [[undefined,[]], [[],[]], [['unknown'],[]], [['ATM-er'],['ATM-er']], [stamps,['ATM-er','PROMPT炼丹师']]]) {
      texts.length = 0;
      renderer.renderBack(ctx, sp, {stamps:ids,inscription});
      assert.doesNotMatch(texts.join(''),/诊断|印章|档案|待盖/);
      assert.deepEqual(texts.filter(t=>/^★ .* ★$/.test(t)),expected.map(label=>'★ '+label+' ★'));
      if (inscription) assert.ok(texts.includes(inscription));
    }
  }
});
