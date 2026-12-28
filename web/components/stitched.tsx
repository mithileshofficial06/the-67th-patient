"use client";

import { useEffect, useRef } from "react";
import { COTTON, cutIntoStitches, drawLooseThread, drawStitch, PINK, type Sewing } from "@/lib/thread";

type Props = {
  text: string;
  as?: "h1" | "h2" | "h3" | "p" | "span";
  pink?: boolean;
  /** How long it takes to sew all of it. */
  seconds?: number;
  /** Seconds to wait before the first stitch. */
  wait?: number;
  className?: string;
  /** Keep everything on one line, and make it smaller if it does not fit. */
  oneLine?: boolean;
};

/** Text sewn into the drape. New text does not just appear: the old thread is pulled out first. */
export function Stitched({ text, as: Tag = "h2", pink = false, seconds = 1.5, wait = 0, className = "", oneLine = false }: Props) {
  const box = useRef<HTMLSpanElement>(null);
  const wanted = useRef({ text, pink, seconds });
  const wake = useRef<() => void>(() => {});

  useEffect(() => {
    wanted.current = { text, pink, seconds };
    wake.current();
  }, [text, pink, seconds]);

  useEffect(() => {
    const frame = box.current!, canvas = frame.querySelector("canvas")!, ctx = canvas.getContext("2d")!;
    const still = matchMedia("(prefers-reduced-motion: reduce)").matches;
    let sewing: Sewing | null = null, now = wanted.current, shown = 0, seen = false, resting = wait, clock = 0, asked = 0, drawn = 0, gone = false;

    const lay = () => {
      const style = getComputedStyle(frame), room = frame.clientWidth || 1;
      const font = (size: number) => `${style.fontWeight} ${size}px ${style.fontFamily}`;
      let size = parseFloat(style.fontSize), lines = [now.text];
      const wide = (words: string) => ((ctx.font = font(size)), ctx.measureText(words).width);
      if (oneLine) size = Math.min(size, (size * (room - 16)) / wide(now.text));
      else {
        lines = [];
        for (const word of now.text.split(" ")) {
          const longer = lines.length ? `${lines[lines.length - 1]} ${word}` : word;
          if (lines.length && wide(longer) < room - 16) lines[lines.length - 1] = longer;
          else lines.push(word);
        }
      }
      sewing = cutIntoStitches(lines, font, size, 0.92);
      const sharp = Math.min(2, devicePixelRatio || 1), edge = Math.ceil(sewing.thick * 3);
      canvas.width = sewing.width * sharp;
      canvas.height = sewing.height * sharp;
      canvas.style.width = `${sewing.width}px`;
      canvas.style.margin = `${-edge}px 0 0 ${-edge}px`;
      ctx.setTransform(sharp, 0, 0, sharp, 0, 0);
      drawn = 0;
    };

    const paint = (pulling: boolean) => {
      if (!sewing) return;
      const colour = now.pink ? PINK : COTTON, until = Math.round(shown * sewing.stitches.length);
      if (until < drawn || pulling) {
        ctx.clearRect(0, 0, sewing.width, sewing.height);
        drawn = 0;
      }
      for (; drawn < until; drawn++) drawStitch(ctx, sewing.stitches[drawn], sewing.thick, colour);
      const last = sewing.stitches[until - 1];
      if (pulling && last && until > 4) {      // the loose end that is being pulled
        const t = clock / 90, reach = Math.min(170, sewing.height * 0.7);
        drawLooseThread(ctx, [[last.x2, last.y2], [last.x2 + reach * 0.3, last.y2 - 12 + 9 * Math.sin(t)], [last.x2 + reach * 0.65, last.y2 - reach * 0.25 + 12 * Math.cos(t * 0.8)], [last.x2 + reach, last.y2 - reach * 0.55]], sewing.thick, colour);
      }
    };

    const step = (time: number) => {
      asked = 0;
      const passed = Math.min(50, time - (clock || time));
      clock = time;
      if (seen && resting > 0 && !still) {
        resting -= passed / 1000;
        asked = requestAnimationFrame(step);
        return;
      }
      const changed = wanted.current.text !== now.text || wanted.current.pink !== now.pink;
      const goal = seen && !changed ? 1 : changed ? 0 : shown;
      if (still) shown = goal;
      else if (goal > shown) shown = Math.min(1, shown + passed / 1000 / now.seconds);
      else if (goal < shown) shown = Math.max(0, shown - passed / 1000 / 0.75);
      paint(goal < shown || (changed && shown > 0));
      if (changed && shown === 0) {
        now = wanted.current;
        lay();
      }
      if (shown !== goal || changed) asked = requestAnimationFrame(step);
      else clock = 0;
    };
    const start = () => {
      if (!asked && !gone) asked = requestAnimationFrame(step);
    };
    wake.current = start;

    const eyes = new IntersectionObserver(([entry]) => {
      if (entry.isIntersecting) {
        seen = true;
        eyes.disconnect();
        start();
      }
    }, { threshold: 0.35 });
    let room = 0;
    const size = new ResizeObserver(() => {
      if (!sewing || frame.clientWidth === room) return;
      room = frame.clientWidth;
      lay();
      paint(false);
    });
    document.fonts.load(`800 40px ${getComputedStyle(frame).fontFamily}`, "The 67").finally(() => {
      if (gone) return;
      room = frame.clientWidth;
      lay();
      eyes.observe(frame);
      size.observe(frame);
    });
    return () => {
      gone = true;
      cancelAnimationFrame(asked);
      eyes.disconnect();
      size.disconnect();
    };
  }, [oneLine, wait]);

  return (
    <Tag className={`font-tall font-extrabold ${className}`}>
      <span className="sr-only">{text}</span>
      <span ref={box} className="block" aria-hidden>
        <canvas className="block max-w-none" />
      </span>
    </Tag>
  );
}
