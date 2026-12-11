// Shared checks for review stills and caption QC. Kept separate so tests can
// import them without launching Chrome.

export function timesAreInvalid(flag, times, duration) {
  if (!flag) return false;
  return flag === true || String(flag).split(',').some(value => !value.trim()) ||
    times.some(time => !Number.isFinite(time) || time < 0 || time >= duration);
}

export function wordSampleStep(allWords, wordCount) {
  return allWords ? 1 : Math.max(1, Math.ceil(wordCount / 60));
}
