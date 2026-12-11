import test from 'node:test';
import assert from 'node:assert/strict';
import {timesAreInvalid, wordSampleStep} from '../scripts/review_args.mjs';

test('--times rejects empty, non-numeric, negative, and out-of-range values', () => {
  assert.equal(timesAreInvalid(true, [], 10), true);
  assert.equal(timesAreInvalid('1,,2', [1, 0, 2], 10), true);
  assert.equal(timesAreInvalid('1,nope', [1, NaN], 10), true);
  assert.equal(timesAreInvalid('-0.1', [-0.1], 10), true);
  assert.equal(timesAreInvalid('10', [10], 10), true);
  assert.equal(timesAreInvalid('0,9.5', [0, 9.5], 10), false);
  assert.equal(timesAreInvalid('', [], 10), false);
});

test('--all-words checks every aligned word and the default samples at most 60', () => {
  assert.equal(wordSampleStep(true, 180), 1);
  assert.equal(wordSampleStep(false, 180), 3);
  assert.equal(wordSampleStep(false, 60), 1);
  assert.equal(wordSampleStep(false, 1), 1);
});
