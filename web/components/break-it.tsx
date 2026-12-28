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
    <section id="break" className="px-5 pt-20 pb-24 sm:px-10 lg:px-[4vw]">
      <Stitched text="Break it on purpose" className="text-[clamp(3rem,7vw,7.5rem)] leading-none" />
      {!bugs ? (
        <Patch className="mt-8 max-w-3xl px-8 py-7 text-xl">Run <code>python run.py your-folder --break all</code> to plant 23 mistakes in this data, one at a time. Then they show up here.</Patch>
      ) : (
        <>
          <p className="mt-5 max-w-[70ch] text-xl leading-snug text-mint lg:text-[1.45rem]">
            We planted {bugs.length} mistakes in our own code and ran the official data through each one. {silent} of the broken versions still print {answer}.
          </p>
          <div className="mt-9 grid items-start gap-x-[3vw] gap-y-10 lg:grid-cols-[minmax(0,40fr)_minmax(0,20fr)_minmax(0,40fr)]">
            <div>
              <Heading n={1} text="Pick a mistake" />
              <Patch className="mt-4 px-5 py-5">
                <fieldset className="gap-x-6 sm:columns-2">
                  <legend className="sr-only">The mistake in the code</legend>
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
              <Heading n={2} text="An ordinary pipeline" />
              <div className="patch mt-4 px-5 pt-5 pb-6 [clip-path:polygon(0_0,100%_0,100%_calc(100%-7px),95%_100%,90%_calc(100%-7px),85%_100%,80%_calc(100%-7px),75%_100%,70%_calc(100%-7px),65%_100%,60%_calc(100%-7px),55%_100%,50%_calc(100%-7px),45%_100%,40%_calc(100%-7px),35%_100%,30%_calc(100%-7px),25%_100%,20%_calc(100%-7px),15%_100%,10%_calc(100%-7px),5%_100%,0_calc(100%-7px))]">
                <p className="text-lg leading-tight">It prints</p>
                <p key={picked ?? "none"} className="print font-print text-[5.5rem] leading-none font-bold">{!bug || bug.same_number ? answer : "Wrong"}</p>
                <p className="mt-2 min-h-[8.6rem] text-lg leading-snug">
                  {!bug ? "It cannot tell whether that is right." : bug.same_number
                    ? <><b className="text-rose">The same number.</b> The mistake is in the code, and nobody notices.</>
                    : <><b className="text-rose">Another number.</b> We do not show it: next to the right one, it could give a small group of patients away.</>}
                </p>
              </div>
            </div>

            <div aria-live="polite">
              <Heading n={3} text="This one" />
              <div className="relative mt-5">
                <Stitched as="p" text={bug ? "No answer" : answer} pink={Boolean(bug)} seconds={1} oneLine className="min-h-[8.2rem] text-[8.6rem] leading-none" />
              </div>
              <p className="min-h-[3.4rem] text-lg leading-snug text-mint">
                {bug ? <>The {report.twins.length} twins went through the broken code, and {bug.problems.length === 1 ? "one check" : `${bug.problems.length} checks`} failed. So the thread is pulled out again.</>
                  : <>All {report.twins.length} twins came out right, so the answer is sewn in.</>}
              </p>
              {patients > 0 && (
                <ol className="mt-4 grid grid-cols-6 gap-x-1.5 gap-y-[3px]" aria-hidden>
                  {Array.from({ length: patients }, (_, n) => (
                    <li key={n} className="relative aspect-[420/78] bg-[url(/art/band-white-small.webp)] bg-[length:100%_100%] text-center font-print text-[clamp(8px,0.8vw,15px)] font-bold text-print">
                      <span className="absolute inset-0 grid place-items-center">{n + 1}</span>
                    </li>
                  ))}
                </ol>
              )}
              <div className="relative mt-2 -ml-[1.5%] overflow-x-clip" key={picked ?? "none"}>
                {problem && stranger ? (
                  <div className="slide-in" style={{ animationDelay: "350ms" }}>
                    <Band pink className="w-full">
                      <div className="flex h-full items-center gap-[3cqw]">
                        <p className="font-tall text-[74cqh] leading-none font-extrabold">{next.replace(/\D/g, "")}</p>
                        <p className={`leading-[1.04] font-bold ${(problem.twin ?? problem.wrong).length > 38 ? "text-[21cqh]" : "text-[29cqh]"}`}>{sentence(problem.twin ?? problem.wrong)}</p>
                      </div>
                    </Band>
                  </div>
                ) : (
                  <div className="relative aspect-[2800/520]">
                    <span className={`absolute inset-x-[7%] inset-y-[17%] grid place-items-center rounded-xl border-[3px] border-dashed text-center font-print text-[clamp(1rem,1.5vw,1.6rem)] leading-tight font-semibold ${problem ? "border-pink text-[#ff9dbd]" : "border-cotton/45 text-cotton/85"}`}>
                      {problem ? `Missing: ${problem.twin}` : `The ${next} place is empty, as it should be`}
                    </span>
                  </div>
                )}
                {problem && <LoosePinkThread className="absolute right-[2%] -bottom-3 h-10 w-32" />}
              </div>
              <p key={`${picked} words`} className="appear mt-2 min-h-[4.2rem] text-xl leading-snug" style={{ animationDelay: "750ms" }}>
                {problem?.twin && <><b>A twin gave it away.</b> {sentence(problem.twin)}: {problem.wrong}.</>}
                {problem && !problem.twin && <><b>The twins do not add up.</b> {sentence(problem.wrong)}.</>}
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
