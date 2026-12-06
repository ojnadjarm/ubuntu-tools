function playPop({ duration = 0.06 } = {}) {
  const ctx = getAudioContext();
  const now = ctx.currentTime;
  const gain = ctx.createGain();
  gain.gain.setValueAtTime(0.95, now);
  gain.gain.exponentialRampToValueAtTime(0.001, now + duration);
}
