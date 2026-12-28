"use client";

import { useEffect, useRef, useState } from "react";
import bad from "@/data/bad-rows.json";
import { sentence } from "@/lib/run";
import { Dish } from "./dish";
import { Stitched } from "./stitched";

/** Which part of the row is the mistake, so that it can be marked. */
const MISTAKE: Record<string, RegExp> = {
  "code is missing or not valid": /diabetes/,
  "date is before birth": /^[^,]+/,
  "date is missing or impossible": /^[^,]+/,
  "result is not a number": /high/,
  "result is impossible": /700/,
  "unit is wrong for this test": /mg\/dL/,
  "unknown patient": /nobody/,
  "row cannot be read": /"a quote that never closes|^[^"]*$/,
  "patient ID is blank": /^/,
};

/** Long IDs and empty ends are cut short, the rest is what the file says. */
const short = (row: string) => row.replace(/([0-9a-f]{8})-[0-9a-f-]{27}/g, "$1…").replace(/,{5,}$/, ",,,…");

export function BadRows() {
  const list = useRef<HTMLOListElement>(null);
  const [seen, setSeen] = useState(false);
  useEffect(() => {
    const eyes = new IntersectionObserver(([entry]) => entry.isIntersecting && setSeen(true), { threshold: 0.25 });
    eyes.observe(list.current!);
    return () => eyes.disconnect();
  }, []);

  return (
    <section id="bad" className="px-5 py-24 sm:px-10 lg:px-[4vw]">
      <Stitched text="Give it broken data" className="text-[clamp(3rem,7vw,7.5rem)] leading-none" />
      <div className="mt-5 grid items-start gap-x-[4vw] gap-y-10 lg:grid-cols-[minmax(0,34fr)_minmax(0,62fr)]">
        <div>
          <p className="max-w-[46ch] text-xl leading-snug text-mint lg:text-[1.45rem]">
            Real files are full of typing mistakes. So we wrote {bad.rows.length} broken rows into the files of a small made-up hospital.
            The program finds every one, says what is wrong with it, and sets it aside. The answer is still {bad.answer}, the same as without them.
          </p>
          <Dish number={String(bad.rows.length)} words="broken rows set aside" className="mx-auto mt-10 max-w-[30rem] lg:mx-0" />
          <Stitched as="p" text={`Still ${bad.answer}`} wait={1.6} oneLine className="mt-8 text-[clamp(4rem,8vw,9rem)] leading-none max-lg:text-center max-lg:[&_canvas]:mx-auto!" />
        </div>
        <ol ref={list} className={`space-y-[7px] ${seen ? "seen" : ""}`}>
          {bad.rows.map(({ file, line, reason, text }, n) => {
            const row = short(text), found = row.match(MISTAKE[reason] ?? /^.*$/)!, end = found.index! + found[0].length;
            return (
              <li key={file + line} className="strip grid items-center gap-x-5 px-4 py-1.5 sm:grid-cols-[minmax(0,1fr)_15.5rem]" style={{ animationDelay: `${n * 110}ms`, rotate: `${((n * 7) % 5 - 2) * 0.12}deg` }}>
                <span className="truncate font-print text-[1.15rem] leading-tight lg:text-[clamp(1rem,1.08vw,1.3rem)]">
                  {row.slice(0, found.index)}<mark style={{ animationDelay: `${500 + n * 110}ms` }}>{found[0] || "\u2003\u2003"}</mark>{row.slice(end)}
                </span>
                <span className="leading-tight">
                  <b className="text-rose">{sentence(reason)}</b>
                  <span className="block text-sm">{file}, line {line}</span>
                </span>
              </li>
            );
          })}
        </ol>
      </div>
    </section>
  );
}
