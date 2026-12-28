"use client";

import { useEffect, useRef } from "react";
import { whole } from "@/lib/run";
import { runFor } from "@/lib/run-for";

/** A number that counts up when it comes into view. Anything else just stands there. */
export function Counting({ text }: { text: string }) {
  const box = useRef<HTMLSpanElement>(null);
  useEffect(() => {
    const goal = Number(text.replaceAll(",", "")), number = box.current!;
    if (!goal) return;
    let stop = () => {};
    const eyes = new IntersectionObserver(([entry]) => {
      if (!entry.isIntersecting) return;
      eyes.disconnect();
      stop = runFor(1.1, (part) => (number.textContent = whole(Math.round(goal * part))));
    }, { threshold: 0.5 });
    eyes.observe(number);
    return () => {
      eyes.disconnect();
      stop();
    };
  }, [text]);
  // the finished number keeps the room free, so that nothing around it jumps while it counts
  return (
    <span className="relative inline-block whitespace-nowrap">
      <span className="invisible" aria-hidden>{text}</span>
      <span ref={box} className="absolute inset-0">{text}</span>
    </span>
  );
}

const DATE = /\d{4}-\d\d-\d\d/, DAY = 86400000, LETTERS = "0123456789abcdef";

/** A date that runs back, day by day, or a name that turns into a made-up ID. */
export function Changing({ was, now }: { was: string; now: string }) {
  const box = useRef<HTMLSpanElement>(null);
  useEffect(() => {
    const [from, to] = [was, now].map((text) => Date.parse(text.match(DATE)?.[0] ?? "")), words = box.current!;
    return runFor(1.5, (part) => {
      if (part === 0) words.textContent = was;
      else if (from) words.textContent = now.replace(DATE, new Date(Math.round((from + (to - from) * part) / DAY) * DAY).toISOString().slice(0, 10));
      else {
        const done = Math.round(part * now.length), rest = Math.round(was.length + (now.length - was.length) * part) - done;
        words.textContent = now.slice(0, done) + Array.from({ length: Math.max(0, rest) }, () => LETTERS[Math.floor(Math.random() * 16)]).join("");
      }
    }, 0.6);
  }, [was, now]);
  return <span ref={box}>{now}</span>;
}

/** The lamp above the table follows the mouse, a little late, like a heavy one does. */
export function Lamp() {
  const light = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (matchMedia("(prefers-reduced-motion: reduce), (pointer: coarse)").matches) return;
    let at = { x: innerWidth * 0.62, y: innerHeight * 0.3 }, goal = at, asked = 0;
    const move = () => {
      at = { x: at.x + (goal.x - at.x) * 0.07, y: at.y + (goal.y - at.y) * 0.07 };
      light.current!.style.transform = `translate3d(${at.x}px, ${at.y}px, 0)`;
      asked = Math.hypot(goal.x - at.x, goal.y - at.y) > 0.5 ? requestAnimationFrame(move) : 0;
    };
    const follow = ({ clientX: x, clientY: y }: PointerEvent) => {
      goal = { x, y };
      asked ||= requestAnimationFrame(move);
    };
    move();
    addEventListener("pointermove", follow, { passive: true });
    return () => {
      cancelAnimationFrame(asked);
      removeEventListener("pointermove", follow);
    };
  }, []);
  return <div ref={light} className="lamp" aria-hidden />;
}

/** A tick or a cross, sewn with one thread. */
export function Mark({ yes, wait = 0, className = "size-9" }: { yes: boolean; wait?: number; className?: string }) {
  return (
    <svg viewBox="0 0 40 40" className={`shrink-0 ${className}`} aria-hidden>
      {(yes ? ["M5 21l11 12L36 7"] : ["M7 7l26 26", "M33 7L7 33"]).map((path, n) => (
        <path key={path} d={path} pathLength="1" className="thread" stroke={yes ? "var(--cotton)" : "#ff7ba6"} style={{ animationDelay: `${wait + n * 260}ms` }} />
      ))}
    </svg>
  );
}
