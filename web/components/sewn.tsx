"use client";

import { type ReactNode, useEffect, useRef } from "react";
import { type Colour, COTTON, drawLooseThread, drawStitch, PINK } from "@/lib/thread";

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

const sway = (ctx: CanvasRenderingContext2D, w: number, h: number) =>
  drawLooseThread(ctx, [[0, h * 0.10], [w * 0.10, h * 0.62], [w * 0.30, h * 1.02], [w * 0.47, h * 0.60], [w * 0.36, h * 0.30], [w * 0.22, h * 0.62], [w * 0.52, h * 0.93], [w * 0.703, h * 0.735]], Math.max(2.6, w * 0.0105), COTTON);
const swayPink = (ctx: CanvasRenderingContext2D, w: number, h: number) =>
  drawLooseThread(ctx, [[0, h * 0.4], [w * 0.25, h * 0.1], [w * 0.5, h * 0.9], [w * 0.75, h * 0.2], [w, h * 0.55]], 3, PINK);

/** The needle is still on its thread: the sewing is not finished. */
export function NeedleOnThread({ className = "" }: { className?: string }) {
  const canvas = useDrawing(sway);
  return (
    <div className={`pointer-events-none relative aspect-[5/2.4] ${className}`} aria-hidden>
      <canvas ref={canvas} className="absolute inset-0 size-full" />
      {/* eslint-disable-next-line @next/next/no-img-element -- exported as plain files */}
      <img src="/art/needle.webp" alt="" className="absolute top-[26%] left-[65.5%] w-[34%]" />
    </div>
  );
}

export function LoosePinkThread({ className = "" }: { className?: string }) {
  return <canvas ref={useDrawing(swayPink)} className={`pointer-events-none ${className}`} aria-hidden />;
}
