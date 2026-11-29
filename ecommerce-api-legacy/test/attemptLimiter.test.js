const test = require('node:test');
const assert = require('node:assert/strict');
const AttemptLimiter = require('../src/utils/attemptLimiter');

test('conta falhas na janela, expira e zera com reset', () => {
    let now = 0;
    const limiter = new AttemptLimiter({ windowMs: 1000, now: () => now });
    limiter.fail('a');
    limiter.fail('a');
    assert.equal(limiter.count('a'), 2);
    now = 999;
    assert.equal(limiter.count('a'), 2);
    now = 1000;
    assert.equal(limiter.count('a'), 0);
    limiter.fail('b');
    limiter.reset('b');
    assert.equal(limiter.count('b'), 0);
});

test('limita a quantidade de chaves rastreadas descartando as mais antigas', () => {
    const limiter = new AttemptLimiter({ windowMs: 1000, maxTracked: 2, now: () => 0 });
    ['a', 'b', 'c'].forEach((key) => limiter.fail(key));
    assert.deepEqual([limiter.count('a'), limiter.count('b'), limiter.count('c')], [0, 1, 1]);
});
