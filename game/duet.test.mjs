import { test } from 'node:test';
import assert from 'node:assert/strict';
import { Duet } from './duet.mjs';

function ready() {
  const d = new Duet();
  d.send('approach', 'A', 0);
  assert.equal(d.send('tick', null, 3.2).sound, 'invitation');
  d.send('tick', null, 7.3);
  assert.equal(d.send('step', 'B', 8), null);
  d.send('step', 'A', 9);
  d.send('crouch', 'A', 10);
  assert.equal(d.send('jump', 'A', 12).mirror, 'Leap');
  assert.equal(d.send('tick', null, 14.3).expected, 'step');
  return d;
}

test('copy the recorded order and finish safely', () => {
  const d = ready();
  assert.equal(d.send('step', 'A', 15).expected, 'crouch');
  assert.equal(d.send('crouch', 'A', 16).expected, 'jump');
  assert.equal(d.send('jump', 'A', 17).state, 'safe');
  assert.equal(d.send('attack', 'B', 18), null);
});
test('cut-in keeps the mistakes and the clock', () => {
  const d = ready();
  d.send('jump', 'A', 15);
  d.send('tick', null, 17);
  const change = d.send('cutIn', 'B', 18);
  assert.equal(change.deadline, 20);
  assert.equal(change.strikes, 1);
  assert.equal(d.send('step', 'A', 19), null);
  assert.equal(d.send('step', 'B', 19.5).expected, 'crouch');
});
test('three misses, chase, then remorse', () => {
  const d = ready();
  for (let i = 0; i < 2; ++i) {
    assert.equal(d.send('tick', null, d.deadline).state, 'correct');
    d.send('tick', null, d.deadline);
  }
  assert.equal(d.send('step', 'A', d.deadline).state, 'tantrum');
  assert.equal(d.send('tick', null, d.deadline).state, 'break');
  assert.equal(d.send('tick', null, d.deadline).state, 'chase');
  assert.equal(d.send('caught', 'A', d.time).sound, 'did-i-break-you');
});
test('flight and losing the chase', () => {
  const d = ready();
  d.send('flee', 'A', 15);
  d.send('tick', null, 17);
  d.send('tick', null, 23);
  assert.equal(d.send('lost', 'A', 24).state, 'escaped');
});
test('attack, disconnect and invalid input', () => {
  const d = new Duet();
  assert.equal(d.send('attack','B',3).state,'tantrum');
  assert.equal(d.send('disconnect','B',4).state,'escaped');
  assert.throws(() => d.send('tick', null, 1), RangeError);
  assert.throws(() => new Duet({length: 0}), RangeError);
});
