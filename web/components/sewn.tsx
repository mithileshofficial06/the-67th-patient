"use client";

import { type ReactNode, useEffect, useRef } from "react";
import { runFor } from "@/lib/run-for";
import { type Colour, COTTON, drawLooseThread, drawStitch, PINK, walkAlong } from "@/lib/thread";

const GREEN: Colour = [34, 112, 100];

/** Draws again whenever its box changes size. */
function useDrawing(draw: (ctx: CanvasRenderingContext2D, width: number, height: number) => void) {
  const canvas = useRef<HTMLCanvasElement>(null);
  useEffect(() => {
    const sheet = canvas.current!, ctx = sheet.getContext("2d")!;
    const size = new ResizeObserver(() => {
      const { clientWidth: width, clientHeight: height } = sheet, sharp = Math.min(2, devicePixelRatio || 1);
      sheet.width = width * sharp;
      sheet.height = height * sharp;
      ctx.setTransform(sharp, 0, 0, sharp, 0, 0);
      draw(ctx, width, height);
    });
    size.observe(sheet);
    return () => size.disconnect();
  }, [draw]);
  return canvas;
}

function hem(ctx: CanvasRenderingContext2D, width: number, height: number) {
  const [inset, long, gap] = [9, 11, 7];
  const side = (length: number, place: (at: number) => [number, number]) => {
    const count = Math.max(1, Math.round((length - inset * 2 + gap) / (long + gap))), each = (length - inset * 2 + gap) / count;
    for (let n = 0; n < count; n++) {
      const [x1, y1] = place(inset + n * each), [x2, y2] = place(inset + n * each + each - gap);
      drawStitch(ctx, { x1, y1, x2, y2, tone: 0.95 + (n % 3) * 0.05 }, 1.9, GREEN);
    }
  };
  side(width, (at) => [at, inset]);
  side(width, (at) => [at, height - inset]);
  side(height, (at) => [inset, at]);
  side(height, (at) => [width - inset, at]);
}

/** White cotton, sewn on along its edge. */
export function Patch({ className = "", children }: { className?: string; children: ReactNode }) {
  const canvas = useDrawing(hem);
  return (
    <div className={`patch ${className}`}>
      <canvas ref={canvas} className="pointer-events-none absolute inset-0 size-full" aria-hidden />
      {children}
    </div>
  );
}

const LOOP: [number, number][] = [[0, 0.1], [0.1, 0.62], [0.3, 1.02], [0.47, 0.6], [0.36, 0.3], [0.22, 0.62], [0.52, 0.93], [0.703, 0.735]];
const swayPink = (ctx: CanvasRenderingContext2D, w: number, h: number) =>
  drawLooseThread(ctx, [[0, h * 0.4], [w * 0.25, h * 0.1], [w * 0.5, h * 0.9], [w * 0.75, h * 0.2], [w, h * 0.55]], 3, PINK);

/** After the last stitch the needle pulls its thread out in a loop and comes to rest: the sewing is not finished. */
export function NeedleOnThread({ className = "", wait = 0 }: { className?: string; wait?: number }) {
  const canvas = useRef<HTMLCanvasElement>(null), needle = useRef<HTMLImageElement>(null);
  useEffect(() => {
    const sheet = canvas.current!, ctx = sheet.getContext("2d")!;
    let part = 0;
    const draw = () => {
      const { clientWidth: w, clientHeight: h } = sheet, sharp = Math.min(2, devicePixelRatio || 1);
      sheet.width = w * sharp;
      sheet.height = h * sharp;
      ctx.setTransform(sharp, 0, 0, sharp, 0, 0);
      const way = walkAlong(LOOP.map(([x, y]) => [x * w, y * h])), end = way.length - 1, at = Math.round(part * end);
      needle.current!.style.opacity = at > 1 ? "1" : "0";
      if (at < 2) return;
      drawLooseThread(ctx, way.slice(0, at + 1), Math.max(2.6, w * 0.0105), COTTON);
      // the needle points where the thread is going, so it has to turn with the loop
      let turn = 0;
      for (let n = at; n < end; n++) {
        const [a, b, c] = [way[n - 1], way[n], way[n + 1]];
        const bend = Math.atan2(c[1] - b[1], c[0] - b[0]) - Math.atan2(b[1] - a[1], b[0] - a[0]);
        turn -= Math.atan2(Math.sin(bend), Math.cos(bend));
      }
      needle.current!.style.transform = `translate(${way[at][0] - way[end][0]}px, ${way[at][1] - way[end][1]}px) rotate(${turn}rad)`;
    };
    const size = new ResizeObserver(draw);
    size.observe(sheet);
    const stop = runFor(2.2, (now) => {
      part = now;
      draw();
    }, wait);
    return () => {
      stop();
      size.disconnect();
    };
  }, [wait]);
  return (
    <div className={`pointer-events-none relative aspect-[5/2.4] ${className}`} aria-hidden>
      <canvas ref={canvas} className="absolute inset-0 size-full" />
      {/* eslint-disable-next-line @next/next/no-img-element -- exported as plain files */}
      <img ref={needle} src="/art/needle.webp" alt="" className="absolute top-[26%] left-[65.5%] w-[34%] origin-[14.1%_66.7%] opacity-0" />
    </div>
  );
}

export function LoosePinkThread({ className = "" }: { className?: string }) {
  return <canvas ref={useDrawing(swayPink)} className={`pointer-events-none ${className}`} aria-hidden />;
}
