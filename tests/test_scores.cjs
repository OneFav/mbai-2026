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
      const {band,color} = ui.previewBand(key,i);
      const level = levels[band];
      assert.ok(Math.abs(level.score-i) <= 12);
      assert.equal(color,colors[band]);
      assert.ok(level.text && level.label);
      labels.add(level.label);
    }
    assert.equal(labels.size,5);
  }
});
