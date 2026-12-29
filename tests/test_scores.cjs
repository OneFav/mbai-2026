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
const keys = ['scaling','memory','abstract','intimacy','survival'];
const ratings = {scaling:32,memory:96,abstract:19,intimacy:87,survival:62};

test('questionnaire order and public catalog', () => {
  const questions = read('questionnaire.md').split(/^## +/m).filter(s=>/^\d+ · /.test(s));
  assert.deepEqual(questions.map(q=>q.split('\n')[0].split(' · ')[2]), keys);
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
      context.drawMBAIEnergy(ctx,514,v,color);
      const marker = fills.find(r => r.color === '#ffffff');
      assert.equal(marker.x + marker.w/2,326 + Math.round(423 * v / 100));
      const cells = fills.filter(r => r.color === color && r.h === 20);
      assert.equal(cells.length,Math.ceil(v / 4));
      assert.ok(cells.every(r => r.x+r.w <= marker.x+marker.w/2));
    }
  }
  fills.length = 0;
  context.drawMBAIEnergy(ctx,514,undefined,null);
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
