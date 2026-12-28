"use client";

import { type ReactNode, useEffect, useRef, useState } from "react";
import lena from "@/data/lena.json";
import { type Report, whole } from "@/lib/run";
import { COTTON, drawLooseThread, drawRunningStitch } from "@/lib/thread";
import { Band, Bars } from "./band";
import { Changing, Counting } from "./moving";
import { Patch } from "./sewn";
import { Stitched } from "./stitched";

/* Lena is one of our twins. Everything printed on her wristband was written down while the real pipeline ran (data/save.py). */
const { raw, clean, hidden } = lena;
const name = `${raw.person.FIRST} ${raw.person.LAST}`;
const daysBetween = (Date.parse(clean.result.day) - Date.parse(clean.drug.day)) / 86400000;

/** "was" is what stood there one step earlier, if the change should be seen. */
type Words = { was: string; now: string };
type Field = { title: string; big: string | Words; small: (string | Words)[] };

const who = { title: "Patient", big: name, small: [`born ${raw.person.BIRTHDATE}, SSN ${raw.person.SSN}`, raw.person.ADDRESS] };
const illness = { title: "Illness", big: raw.diagnosis.DESCRIPTION, small: [`code ${raw.diagnosis.CODE}`, raw.diagnosis.START] };
const cleanDrug = { title: "First drug", big: clean.drug.drug, small: [`from ${clean.drug.day}`] };
const cleanTest = { title: "Lab test", big: `${clean.result.value} ${clean.result.unit}`, small: ["HbA1c", clean.result.day] };
const hiddenFields: Field[] = [
  { title: "Patient", big: hidden.person.patient_id, small: [`${hidden.drug.age} years old on day one`] },
  { ...illness, small: [`code ${hidden.diagnosis.code}`, hidden.diagnosis.day] },
  { ...cleanDrug, small: [`from ${hidden.drug.day}`] },
  { ...cleanTest, small: ["HbA1c", hidden.result.day] },
];

const hiding: Field[] = [
  { title: "Patient", big: { was: name, now: hidden.person.patient_id }, small: hiddenFields[0].small },
  { ...illness, small: [`code ${hidden.diagnosis.code}`, { was: raw.diagnosis.START, now: hidden.diagnosis.day }] },
  { ...cleanDrug, small: [{ was: `from ${clean.drug.day}`, now: `from ${hidden.drug.day}` }] },
  { ...cleanTest, small: ["HbA1c", { was: clean.result.day, now: hidden.result.day }] },
];
const words = (text: string | Words) => (typeof text === "string" ? text : text.now);

type Step = { name: string; title: string; text: ReactNode; facts: [string, string][]; band: Field[]; notes: string[]; passed?: boolean };

function steps(report: Report): Step[] {
  const sum = (key: "rows" | "kept") => report.files?.reduce((all, file) => all + file[key], 0) ?? 0;
  const rule = (words: string) => Object.entries({ ...report.changed, ...report.noted }).find(([text]) => text.includes(words))?.[1] ?? 0;
  const right = report.twins.filter((twin) => twin.right).length;
  return [
    {
      name: "Load", title: "This is Lena",
      text: "She is one patient in the files of a hospital. First the program copies every row of those files, and throws nothing away. This is what they say about her, exactly as it was typed.",
      facts: [[whole(sum("rows")), "rows copied"], ["4", "files"]],
      band: [who, illness,
        { title: "First drug", big: raw.drug.DESCRIPTION, small: [raw.drug.START] },
        { title: "Lab test", big: raw.result.DESCRIPTION, small: [`${raw.result.VALUE} ${raw.result.UNITS}`, raw.result.DATE] }],
      notes: ["Anyone could find her with this", "", "Hard to compare", "A long name for a blood sugar test"],
    },
    {
      name: "Clean", title: "Now it is tidy",
      text: "Hospitals write the same thing in many ways. So every drug gets one simple name, every test gets one unit, and every time becomes a plain date. A row that makes no sense is set aside, with a reason.",
      facts: [[whole(rule("generic names")), "drug names made simple"], [whole(rule("converted")), "test results converted"], [whole(sum("rows") - sum("kept")), "rows set aside"]],
      band: [who, illness, cleanDrug, cleanTest],
      notes: ["", "Already fine", "One simple name", "Short name, one unit"],
    },
    {
      name: "Hide", title: "Nobody can find her now",
      text: `Her name, address and numbers are replaced by one made-up ID. All her dates move back by the same secret number of days, ${hidden.person.days_back} for her. So the time between two dates stays right: ${daysBetween} days are still ${daysBetween} days.`,
      facts: [[String(report.leaks ?? 0), "personal details left at the end"]],
      band: hiding,
      notes: ["No name, no address", ...Array(3).fill(`${hidden.person.days_back} days earlier`)],
    },
    {
      name: "Count", title: "Does she count?",
      text: "The question becomes four simple checks. A patient has to pass all of them. Lena does, so she counts.",
      facts: report.answer === null ? [] : [[String(report.answer), "real patients pass too"]],
      band: hiddenFields, passed: true,
      notes: ["18 or older", "Type 2 diabetes", "Takes metformin", `Above 5.7 %, ${daysBetween} days later`],
    },
    {
      name: "Check", title: "Lena is not real",
      text: `We made her up. That is how we know the right result: she must be counted. ${report.twins.length} patients like her hide among the real ones, and the first four steps cannot tell them apart. If one of them comes out wrong, there is no answer.`,
      facts: [[`${right} of ${report.twins.length}`, "came out right this time"]],
      band: hiddenFields, passed: true, notes: [],
    },
  ];
}

const LINE = 34;      // the seam runs this far below the top of its box
const seam = (x: number) => LINE + 3 * Math.sin(x / 95);

export function Journey({ report }: { report: Report }) {
  const section = useRef<HTMLElement>(null), canvas = useRef<HTMLCanvasElement>(null), needle = useRef<HTMLImageElement>(null), table = useRef<HTMLDivElement>(null);
  const [at, setAt] = useState(0);
  const all = steps(report), step = all[at], turned = at === all.length - 1;
  const count = all.length;

  useEffect(() => {
    const sheet = canvas.current!, ctx = sheet.getContext("2d")!;
    const still = matchMedia("(prefers-reduced-motion: reduce)").matches;
    let asked = 0, sewn = 0;
    const draw = () => {
      asked = 0;
      const { top, height } = section.current!.getBoundingClientRect();
      const goal = Math.min(1, Math.max(0, -top / (height - innerHeight)));
      sewn = still || Math.abs(goal - sewn) < 0.0004 ? goal : sewn + (goal - sewn) * 0.14;
      setAt(Math.min(count - 1, Math.floor(goal * count * 0.999)));
      const { clientWidth: width, clientHeight: high } = sheet, sharp = Math.min(2, devicePixelRatio || 1);
      if (sheet.width !== Math.round(width * sharp)) {
        sheet.width = Math.round(width * sharp);
        sheet.height = Math.round(high * sharp);
      }
      ctx.setTransform(sharp, 0, 0, sharp, 0, 0);
      ctx.clearRect(0, 0, width, high);
      // a chalk line shows where the seam will go
      ctx.setLineDash([2, 7]);
      ctx.strokeStyle = "rgba(255,255,255,0.35)";
      ctx.lineWidth = 2;
      ctx.beginPath();
      for (let x = 0; x <= width; x += 12) ctx.lineTo(x, seam(x));
      ctx.stroke();
      ctx.setLineDash([]);
      const head = Math.max(8, sewn * (width - 96)), dive = Math.sin((head / 26) * Math.PI);
      drawRunningStitch(ctx, seam, 2, head, 3.6, COTTON);
      const size = 104, [hx, hy] = [head + 15, seam(head) - 7 - 6 * Math.abs(dive)];
      drawLooseThread(ctx, [[head, seam(head)], [head + 6, seam(head) - 1], [hx, hy]], 3.2, COTTON);
      needle.current!.style.transform = `translate(${hx - size * 0.141}px, ${hy - size * 0.667}px) rotate(${10 + 9 * dive}deg)`;
      if (sewn !== goal) asked = requestAnimationFrame(draw);
    };
    const wake = () => {
      asked ||= requestAnimationFrame(draw);
    };
    wake();
    addEventListener("scroll", wake, { passive: true });
    addEventListener("resize", wake);
    return () => {
      cancelAnimationFrame(asked);
      removeEventListener("scroll", wake);
      removeEventListener("resize", wake);
    };
  }, [count]);

  // the thread tugs at the wristband whenever a new step begins
  useEffect(() => {
    if (at === 0 || matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    table.current!.animate([{ translate: "-38px 0", rotate: "0.5deg" }, { translate: "10px 0", rotate: "-0.25deg", offset: 0.55 }, { translate: "0 0", rotate: "0deg" }], { duration: 760, easing: "cubic-bezier(0.25, 0.7, 0.3, 1)" });
  }, [at]);

  const go = (n: number) => {
    const box = section.current!;
    scrollTo({ top: box.offsetTop + ((n + 0.5) / count) * (box.offsetHeight - innerHeight) });
  };

  return (
    <section id="story" ref={section} style={{ height: `${count * 100 + 60}svh` }} aria-label="How it works, in five steps">
      <div className="sticky top-0 flex h-svh flex-col overflow-hidden px-5 pt-[3.5svh] pb-[3svh] sm:px-10 lg:px-[4vw]">
        <div className="relative">
          <canvas ref={canvas} className="pointer-events-none absolute inset-x-0 top-0 h-[70px] w-full" aria-hidden />
          {/* eslint-disable-next-line @next/next/no-img-element -- exported as plain files */}
          <img ref={needle} src="/art/needle.webp" alt="" className="pointer-events-none absolute top-0 left-0 z-10 w-[104px] origin-[14.1%_66.7%]" />
          <ol className="relative grid grid-cols-5 pt-[62px]">
            {all.map(({ name }, n) => (
              <li key={name}>
                <button onClick={() => go(n)} aria-current={n === at ? "step" : undefined}
                  className={`cursor-pointer text-left font-tall text-xl leading-none font-extrabold transition-opacity duration-300 sm:text-3xl ${n === at ? "" : "opacity-75"}`}>
                  <span className={`mr-2 inline-grid size-[1.35em] place-items-center rounded-full text-[0.8em] transition-colors duration-300 ${n === at ? "bg-pink text-white" : "bg-cotton text-drape"}`}>{n + 1}</span>
                  <span className="max-sm:block max-sm:pt-1">{name}</span>
                </button>
              </li>
            ))}
          </ol>
        </div>

        <div className="mt-[4.5svh] grid gap-x-[5vw] gap-y-4 lg:grid-cols-[minmax(0,66fr)_minmax(0,29fr)]">
          <div className="min-h-[24svh] lg:min-h-[29svh]">
            <Stitched text={step.title} pink={turned} oneLine seconds={0.8} className="text-[clamp(3.2rem,min(9.5vw,18svh),12rem)] leading-none" />
            <p key={at} className="appear mt-3 max-w-[58ch] text-lg leading-snug text-mint sm:text-xl lg:text-[min(1.65rem,3svh)]">{step.text}</p>
          </div>
          <div className="relative">
            <dl key={at} className="appear flex flex-wrap content-start gap-x-8 gap-y-3 lg:block lg:space-y-2.5 lg:pt-1">
              {step.facts.map(([number, words]) => (
                <div key={words} className="lg:flex lg:items-baseline lg:gap-4">
                  <dd className="font-tall text-4xl leading-none font-extrabold whitespace-nowrap lg:text-[clamp(2.4rem,3.6vw,4.4rem)]"><Counting text={number} /></dd>
                  <dt className="text-base leading-tight text-mint lg:text-[min(1.5rem,1.4vw)]">{words}</dt>
                </div>
              ))}
            </dl>
            <p className="mt-5 flex items-center gap-5 max-lg:hidden">
              {turned ? <a className="tag" href="#twins">Meet the others</a> : <button className="tag cursor-pointer" onClick={() => go(at + 1)}>Next: {all[at + 1].name}</button>}
              {at === 0 && <span className="flex items-center gap-2 text-lg text-mint">or keep scrolling <Down /></span>}
            </p>
            {at === 0 && <p className="absolute right-0 bottom-2 flex items-center gap-2 text-mint lg:hidden">Keep scrolling <Down /></p>}
          </div>
        </div>

        {/* on a phone the wristband is too small to read, so the same words are on a label above it */}
        <Patch className={`mt-auto grid grid-cols-2 gap-x-5 gap-y-3 px-6 py-5 font-print lg:hidden ${turned ? "invisible" : ""}`}>
          {step.band.map(({ title, big, small }) => (
            <div key={title} className="min-w-0">
              <p className="text-sm leading-tight font-semibold opacity-70">{title}</p>
              <p className="text-xl leading-[1.05] font-bold break-words">{words(big)}</p>
              {small.map(words).map((text) => <p key={text} className="truncate leading-tight">{text}</p>)}
            </div>
          ))}
        </Patch>
        <div ref={table} className="mt-5 [perspective:2200px] max-lg:[@media(max-height:760px)]:hidden lg:mt-auto">
          <div className={`relative -mx-[3%] transition-transform duration-[1100ms] ease-[cubic-bezier(0.5,0,0.2,1)] [transform-style:preserve-3d] ${turned ? "[transform:rotateX(180deg)]" : ""}`}>
            <Band className="[backface-visibility:hidden]">
              <div className="grid h-full grid-cols-[8cqw_27cqw_17cqw_24cqw_minmax(0,1fr)] gap-x-[1.8cqw]">
                <Bars of={raw.person.Id} className="h-full w-full py-[4cqh]" />
                {step.band.map((field) => <Print key={field.title} {...field} />)}
              </div>
            </Band>
            <Band pink className="!absolute inset-0 [transform:rotateX(180deg)] [backface-visibility:hidden]">
              <div className="flex h-full items-center gap-[3cqw]">
                <p className="font-tall text-[78cqh] leading-none font-extrabold whitespace-nowrap">Made up</p>
                <p className="text-[22cqh] leading-[1.08] font-semibold text-balance">{name} never existed. We invented her, so we know the right result before the program starts: count her.</p>
              </div>
            </Band>
          </div>
          <ul key={at} className={`-mx-[3%] hidden min-h-[4.6rem] px-[14.4%] text-lg leading-tight lg:grid lg:grid-cols-[8%_27%_17%_24%_minmax(0,1fr)] lg:gap-x-[1.8%] ${turned ? "invisible" : ""}`}>
            <li aria-hidden />
            {step.notes.map((note, n) => (
              <li key={n} className="appear" style={{ animationDelay: `${300 + n * 140}ms` }}>
                {note && (
                  <>
                    <svg viewBox="0 0 8 26" className="mb-1 h-6 w-2" aria-hidden><path d="M4 0v26" stroke="var(--cotton)" strokeWidth="2.5" strokeDasharray="7 4" strokeLinecap="round" /></svg>
                    {step.passed && <Tick />}{note}
                  </>
                )}
              </li>
            ))}
          </ul>
        </div>
      </div>
    </section>
  );
}

function Down() {
  return (
    <svg viewBox="0 0 24 34" className="down h-7 w-5" aria-hidden>
      <path d="M12 2v28M3 21l9 9 9-9" fill="none" stroke="currentColor" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

function Tick() {
  return (
    <svg viewBox="0 0 24 20" className="mr-2 inline-block h-5 w-6 align-[-3px]" aria-label="Yes:" role="img">
      <path d="M2 11l7 7L22 2" fill="none" stroke="#ff7ba6" strokeWidth="4" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

function Print({ title, big, small }: Field) {
  const length = words(big).length;
  const put = (text: string | Words) => (typeof text === "string" ? text : <Changing {...text} />);
  const move = (text: string | Words) => (typeof text === "string" ? "print" : "");
  return (
    <div className="min-w-0 self-center">
      <p className="text-[max(9px,11.5cqh)] leading-none font-semibold opacity-65">{title}</p>
      <p key={words(big)} className={`${move(big)} font-bold ${length > 30 ? "text-[16.5cqh] leading-[1.02]" : length > 15 ? "text-[23cqh] leading-[1.15] whitespace-nowrap" : "text-[31cqh] leading-[1.1] whitespace-nowrap"}`}>{put(big)}</p>
      {small.map((text, n) => <p key={words(text)} className={`${move(text)} truncate text-[max(9px,13.5cqh)] leading-[1.18]`} style={{ animationDelay: `${120 + n * 90}ms` }}>{put(text)}</p>)}
    </div>
  );
}
