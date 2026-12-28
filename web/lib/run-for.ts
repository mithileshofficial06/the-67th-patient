/** Calls draw(0 … 1) for every picture, for the given seconds: fast at first, slow at the end. Returns a function that stops it. */
export function runFor(seconds: number, draw: (part: number) => void, wait = 0) {
  if (matchMedia("(prefers-reduced-motion: reduce)").matches) {
    draw(1);
    return () => {};
  }
  let asked = 0, start = 0;
  const step = (time: number) => {
    start ||= time + wait * 1000;
    const part = Math.min(1, Math.max(0, (time - start) / 1000 / seconds));
    draw(1 - (1 - part) ** 3);
    if (part < 1) asked = requestAnimationFrame(step);
  };
  asked = requestAnimationFrame(step);
  return () => cancelAnimationFrame(asked);
}
