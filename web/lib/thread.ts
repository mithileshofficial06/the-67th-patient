/** Sewing: letters become stitches, and stitches become thread that lies on the cloth. */

export type Colour = [number, number, number];
export const COTTON: Colour = [250, 246, 235];
export const PINK: Colour = [255, 66, 128];

export type Stitch = { x1: number; y1: number; x2: number; y2: number; tone: number };
export type Sewing = { stitches: Stitch[]; width: number; height: number; thick: number };

const ink = (colour: Colour, tone: number, alpha = 1) => `rgba(${colour.map((c) => Math.min(255, Math.round(c * tone))).join(",")},${alpha})`;

/** The same "random" numbers every time, so the cloth looks the same after a resize. */
function dice(seed: number) {
  return () => {
    seed = (seed * 1664525 + 1013904223) % 4294967296;
    return seed / 4294967296;
  };
}

function line(ctx: CanvasRenderingContext2D, x1: number, y1: number, x2: number, y2: number) {
  ctx.beginPath();
  ctx.moveTo(x1, y1);
  ctx.lineTo(x2, y2);
  ctx.stroke();
}

/** One stitch: a shadow on the cloth, a round thread that dives in at both ends, and the lamp's light on top of it. */
export function drawStitch(ctx: CanvasRenderingContext2D, { x1, y1, x2, y2, tone }: Stitch, thick: number, colour: Colour) {
  ctx.lineCap = "round";
  ctx.lineWidth = thick * 1.25;
  ctx.strokeStyle = "rgba(2,26,22,0.42)";
  line(ctx, x1 + thick * 0.45, y1 + thick * 0.75, x2 + thick * 0.45, y2 + thick * 0.75);
  ctx.strokeStyle = ink(colour, 0.5 * tone);
  ctx.lineWidth = thick * 1.12;
  line(ctx, x1, y1, x2, y2);
  const along = ctx.createLinearGradient(x1, y1, x2, y2);
  along.addColorStop(0, ink(colour, 0.6 * tone));
  along.addColorStop(0.2, ink(colour, 0.9 * tone));
  along.addColorStop(0.5, ink(colour, tone));
  along.addColorStop(0.8, ink(colour, 0.88 * tone));
  along.addColorStop(1, ink(colour, 0.56 * tone));
  ctx.strokeStyle = along;
  ctx.lineWidth = thick * 0.84;
  line(ctx, x1, y1 - thick * 0.06, x2, y2 - thick * 0.06);
  ctx.strokeStyle = "rgba(255,255,255,0.32)";
  ctx.lineWidth = thick * 0.24;
  const [sx, sy] = [(x2 - x1) * 0.2, (y2 - y1) * 0.2];
  line(ctx, x1 + sx, y1 + sy - thick * 0.24, x2 - sx, y2 - sy - thick * 0.24);
}

/** Cuts lines of text into stitches, the way an embroidery machine fills a letter. */
export function cutIntoStitches(lines: string[], font: (size: number) => string, size: number, leading: number): Sewing {
  const thick = Math.min(3.7, Math.max(1.7, 1.05 + size * 0.0078));
  const longest = Math.min(44, Math.max(15, size * 0.15));
  const edge = Math.ceil(thick * 3);
  const mask = document.createElement("canvas").getContext("2d", { willReadFrequently: true })!;
  mask.font = font(size);
  const wide = Math.max(...lines.map((text) => mask.measureText(text).width));
  const width = Math.ceil(wide + edge * 2), height = Math.ceil(size * (0.98 + (lines.length - 1) * leading) + edge * 2);
  mask.canvas.width = width;
  mask.canvas.height = height;
  mask.font = font(size);
  mask.textBaseline = "alphabetic";
  lines.forEach((text, n) => mask.fillText(text, edge, edge + size * (0.84 + n * leading)));
  const alpha = mask.getImageData(0, 0, width, height).data;
  const inside = (x: number, y: number) => x >= 0 && y >= 0 && x < width && y < height && alpha[((y | 0) * width + (x | 0)) * 4 + 3] > 120;

  const roll = dice(67);
  const slope = -0.16;      // stitches never run quite level
  const stitches: (Stitch & { when: number })[] = [];
  for (let start = -10; start < height + width * 0.2; start += thick * 1.02) {
    let from = -1;
    const row = Math.round(start / thick);
    for (let x = 0; x <= width; x++) {
      const y = start + x * slope;
      const cloth = x === width || !inside(x, y);
      if (!cloth && from < 0) from = x;
      if (!cloth || from < 0) continue;
      const run = x - from;
      if (run > 2) {
        // a long run is broken into several stitches, and the breaks move from row to row, like bricks
        let cut = from + (run > longest * 1.35 ? ((row % 3) / 3 + 0.34) * longest : run);
        for (let a = from; a < x - 0.5; a = cut, cut += longest) {
          let b = Math.min(cut, x);
          if (x - b < longest * 0.3) b = x;
          const [j, k] = [roll() - 0.5, roll() - 0.5];
          stitches.push({ x1: a + j, y1: start + a * slope, x2: b + k, y2: start + b * slope, tone: 0.93 + roll() * 0.12, when: Math.floor((a + b) / 2 / (size * 0.42)) * 1.2 + (start + ((a + b) / 2) * slope) / size + Math.floor(start / (size * leading)) * 2 });
          if (b === x) break;
        }
      }
      from = -1;
    }
  }
  stitches.sort((a, b) => a.when - b.when);
  return { stitches, width, height, thick };
}

/** A row of single stitches along a curve, up to a length. Returns the point and the direction where the thread comes out. */
export function drawRunningStitch(ctx: CanvasRenderingContext2D, curve: (x: number) => number, from: number, to: number, thick: number, colour: Colour, stitch = 17, gap = 9) {
  for (let x = from, n = 0; x < to; x += stitch + gap, n++) {
    const end = Math.min(x + stitch, to);
    ctx.fillStyle = "rgba(2,26,22,0.45)";
    for (const hole of end === to ? [x] : [x, end]) {
      ctx.beginPath();
      ctx.ellipse(hole, curve(hole) + 0.6, thick * 0.75, thick * 0.6, 0, 0, 7);
      ctx.fill();
    }
    if (end - x > 1) drawStitch(ctx, { x1: x, y1: curve(x), x2: end, y2: curve(end) + (n % 2 ? 0.5 : -0.5), tone: 0.97 + (n % 3) * 0.03 }, thick, colour);
  }
}

/** The curve that drawLooseThread draws, in small steps, so that it can be followed up to any place. */
export function walkAlong(points: [number, number][], steps = 24) {
  const way: [number, number][] = [points[0]], last = points[points.length - 1];
  let [ax, ay] = points[0];
  for (let n = 1; n < points.length; n++) {
    const [cx, cy] = points[n], [bx, by] = n < points.length - 1 ? [(cx + points[n + 1][0]) / 2, (cy + points[n + 1][1]) / 2] : last;
    for (let k = 1; k <= steps; k++) {
      const t = k / steps, u = 1 - t;
      way.push([u * u * ax + 2 * u * t * cx + t * t * bx, u * u * ay + 2 * u * t * cy + t * t * by]);
    }
    [ax, ay] = [bx, by];
  }
  return way;
}

/** Thread that lies loose on the cloth. The points are joined by a smooth curve. */
export function drawLooseThread(ctx: CanvasRenderingContext2D, points: [number, number][], thick: number, colour: Colour) {
  const trace = (dx: number, dy: number) => {
    ctx.beginPath();
    ctx.moveTo(points[0][0] + dx, points[0][1] + dy);
    for (let n = 1; n < points.length - 1; n++) {
      const [x, y] = points[n], [nx, ny] = points[n + 1];
      ctx.quadraticCurveTo(x + dx, y + dy, (x + nx) / 2 + dx, (y + ny) / 2 + dy);
    }
    const [x, y] = points[points.length - 1];
    ctx.lineTo(x + dx, y + dy);
    ctx.stroke();
  };
  ctx.lineCap = ctx.lineJoin = "round";
  ctx.strokeStyle = "rgba(2,26,22,0.36)";
  ctx.lineWidth = thick * 1.3;
  trace(thick * 0.9, thick * 1.6);
  ctx.strokeStyle = ink(colour, 0.55);
  ctx.lineWidth = thick * 1.1;
  trace(0, 0);
  ctx.strokeStyle = ink(colour, 0.95);
  ctx.lineWidth = thick * 0.78;
  trace(-thick * 0.06, -thick * 0.1);
  ctx.setLineDash([thick * 0.7, thick * 0.9]);      // the twist of the thread
  ctx.strokeStyle = "rgba(255,255,255,0.5)";
  ctx.lineWidth = thick * 0.26;
  trace(-thick * 0.2, -thick * 0.24);
  ctx.setLineDash([]);
}
