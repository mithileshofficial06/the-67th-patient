"use client";

import { useRef, useState } from "react";
import { type Bug, place, readProblem, type Report, sentence } from "@/lib/run";
import { Band } from "./band";
import { LoosePinkThread, Patch } from "./sewn";
import { Stitched } from "./stitched";
import { Stud } from "./twin-pairs";

const MOST = 66;
const GROUPS: [string, string[]][] = [
  ["Age", ["age", "age-year", "age-today", "age-restart", "age-at-test"]],
  ["Dates", ["same-day", "india", "new-york", "impossible-day"]],
  ["Illness and drug", ["diagnosis", "diagnosis-word", "last-start", "no-stop"]],
  ["Lab test", ["limit", "other-test", "units", "average", "latest", "first-result"]],
  ["Rows", ["rows", "repeats", "cut-off", "unknown"]],
];

export function BreakIt({ report, bugs }: { report: Report; bugs: Bug[] | null }) {
  const [picked, setPicked] = useState<string | null>(null);
  const result = useRef<HTMLDivElement>(null);
  const bug = bugs?.find((b) => b.key === picked) ?? null;
  const answer = report.answer === null ? "No answer" : String(report.answer);
  const patients = Math.min(MOST, report.answer ?? 0);
  const next = place((report.answer ?? 9) + 1);
  const problem = bug ? readProblem(bug.problems[0], report.twins) : null;
  const stranger = problem?.kind === "intruder" || problem?.kind === "count";
  const silent = bugs?.filter((b) => b.same_number).length ?? 0;
  const listed = GROUPS.map(([title, keys]) => ({ title, bugs: keys.flatMap((key) => bugs?.find((b) => b.key === key) ?? []) }));
  const rest = bugs?.filter((b) => !GROUPS.some(([, keys]) => keys.includes(b.key))) ?? [];
  if (rest.length) listed.push({ title: "More", bugs: rest });

  // on a phone the result is far below the list
  const pick = (key: string | null) => {
    setPicked(key);
    if (innerWidth < 1024) result.current?.scrollIntoView();
  };

  return (
    <section id="break" className="px-5 pt-[clamp(2.5rem,7svh,5rem)] pb-24 sm:px-10 lg:px-[4vw]">
      <Stitched text="Try to break it" className="text-[clamp(3rem,min(7vw,13svh),7.5rem)] leading-none" />
      {!bugs ? (
        <Patch className="mt-8 max-w-3xl px-8 py-7 text-xl">Run <code>python run.py your-folder --break all</code> to plant 23 mistakes in this data, one at a time. Then they show up here.</Patch>
      ) : (
        <>
          <p className="mt-4 max-w-[78ch] text-xl leading-snug text-mint lg:text-[clamp(1.15rem,1.21vw,1.45rem)]">
            We built {bugs.length} mistakes into our own program, one at a time, and ran the real files through each of them. {silent} of these
            broken programs still print {answer}. <b className="text-cotton">Your turn: pick a mistake, and see who notices.</b>
          </p>
          <div className="mt-[clamp(1.2rem,3svh,2.2rem)] grid items-start gap-x-[3vw] gap-y-10 lg:grid-cols-[minmax(0,40fr)_minmax(0,20fr)_minmax(0,40fr)]">
            <div>
              <Heading n={1} text="Pick a mistake" />
              <Patch className="mt-4 px-5 py-5">
                <fieldset className="gap-x-6 sm:columns-2">
                  <legend className="sr-only">The mistake in the program</legend>
                  <Choice name="No mistake" on={!bug} pick={() => pick(null)} />
                  {listed.map((group) => (
                    <div key={group.title} className="break-inside-avoid">
                      <p className="pt-2.5 pb-0.5 font-tall text-lg leading-none font-extrabold text-drape">{group.title}</p>
                      {group.bugs.map((b) => <Choice key={b.key} name={sentence(b.what)} on={b.key === picked} pick={() => pick(b.key)} />)}
                    </div>
                  ))}
                </fieldset>
              </Patch>
            </div>

            <div ref={result} aria-live="polite" className="max-lg:scroll-mt-6">
              <Heading n={2} text="An ordinary program" />
              {/* the paper comes out of the slot of a printer */}
              <div className="mt-4 h-2.5 rounded-full bg-[#0a332d] shadow-[inset_0_2px_3px_rgb(0_0_0/0.6),0_1px_0_rgb(255_255_255/0.16)]" />
              <div className="mx-1.5 -mt-1 overflow-hidden">
                <div key={picked ?? "none"} className="patch paper rounded-t-none px-5 pt-6 pb-6">
                  <p className="text-lg leading-tight">It prints</p>
                  <p className="font-print text-[5.5rem] leading-none font-bold">{!bug || bug.same_number ? answer : "Wrong"}</p>
                  <p className="mt-2 min-h-[8.6rem] text-lg leading-snug">
                    {!bug ? "Is that right? It cannot tell you." : bug.same_number
                      ? <><b className="text-rose">The same number.</b> The program is broken, and nobody notices.</>
                      : <><b className="text-rose">Another number.</b> We do not show it: next to the right one, it could give a small group of patients away.</>}
                  </p>
                </div>
              </div>
            </div>

            <div aria-live="polite">
              <Heading n={3} text="Our program" />
              <Stitched as="p" text={bug ? "No answer" : answer} pink={Boolean(bug)} seconds={1} oneLine className="mt-4 min-h-[1em] text-[clamp(5.4rem,15svh,8.6rem)] leading-none" />
              <p className="min-h-[3.4rem] text-lg leading-snug lg:text-xl">
                {problem?.twin && <><b>This made-up patient gave it away:</b> {problem.wrong}.</>}
                {problem && !problem.twin && <><b>Our made-up patients do not add up.</b> {sentence(problem.wrong)}.</>}
                {!problem && <>All {report.twins.length} made-up patients came out right, so the answer is sewn in.</>}
              </p>
              <div className="relative mt-1 -ml-[1.5%] overflow-x-clip" key={picked ?? "none"}>
                {problem && stranger ? (
                  <div className="slide-in" style={{ animationDelay: "350ms" }}>
                    <Band pink className="w-full">
                      <div className="flex h-full items-center gap-[3cqw]">
                        <p className="font-tall text-[74cqh] leading-none font-extrabold">{next.replace(/\D/g, "")}</p>
                        <p className={`leading-[1.04] font-bold ${(problem.twin ?? "").length > 38 ? "text-[24cqh]" : "text-[33cqh]"}`}>{problem.twin ? sentence(problem.twin) : "Somebody was counted more than once"}</p>
                      </div>
                    </Band>
                  </div>
                ) : (
                  <div className="relative aspect-[2800/520]">
                    <span className={`absolute inset-x-[7%] inset-y-[17%] grid place-items-center rounded-xl border-[3px] border-dashed text-center font-print text-[clamp(1rem,1.5vw,1.6rem)] leading-tight font-semibold ${problem ? "appear border-pink text-[#ff9dbd]" : "border-cotton/45 text-cotton/85"}`}>
                      {problem ? `${problem.kind === "mislaid" ? "Rows in the wrong place" : "Missing"}: ${problem.twin}` : `The ${next} place is empty, as it should be`}
                    </span>
                  </div>
                )}
                {problem && <LoosePinkThread className="absolute right-[2%] -bottom-3 h-10 w-32" />}
              </div>
              {patients > 0 && (
                <ol key={`${picked} checked`} className="mt-5 grid grid-cols-11 gap-x-1 gap-y-1" aria-hidden>
                  {Array.from({ length: patients }, (_, n) => (
                    <li key={n} className="checked relative aspect-[420/92] bg-[url(/art/band-white-small.webp)] bg-[length:100%_100%] text-center font-print text-[0px] leading-none font-bold text-print 2xl:text-[clamp(9px,0.68vw,13px)]" style={{ animationDelay: `${n * 11}ms` }}>
                      <span className="absolute inset-0 grid place-items-center">{n + 1}</span>
                    </li>
                  ))}
                </ol>
              )}
              <p className="mt-2 text-lg leading-snug text-mint">
                {bug ? <>{bug.problems.length === 1 ? "One check" : `${bug.problems.length} checks`} failed. So the answer is pulled out again, thread by thread.</> : <>These are the {patients} real patients.</>}
              </p>
            </div>
          </div>
        </>
      )}
    </section>
  );
}

function Heading({ n, text }: { n: number; text: string }) {
  return (
    <h3 className="flex items-center gap-[0.4em] font-tall text-3xl leading-none font-extrabold lg:text-[clamp(1.35rem,1.56vw,1.9rem)]">
      <span className="grid size-[1.35em] shrink-0 place-items-center rounded-full bg-cotton text-[0.8em] text-drape">{n}</span>{text}
    </h3>
  );
}

function Choice({ name, on, pick }: { name: string; on: boolean; pick: () => void }) {
  return (
    <label className="group relative flex cursor-pointer items-center gap-2 rounded-md py-[3px] text-[1.06rem] leading-[1.15] has-focus-visible:outline-3 has-focus-visible:outline-rose">
      <input type="radio" name="mistake" className="sr-only" checked={on} onChange={pick} />
      <Stud shut={on} className="size-7" />
      <span className={`${on ? "font-bold text-rose" : ""} underline-offset-3 group-hover:underline`}>{name}</span>
    </label>
  );
}
