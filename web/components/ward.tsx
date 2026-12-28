"use client";

import { useState } from "react";
import { type Bug, place, readProblem, type Report, sentence } from "@/lib/run";

const MOST_BEDS = 300;

type Look = "asleep" | "empty" | "intruder" | "missing";

function Bed({ look }: { look: Look }) {
  const someone = look === "asleep" || look === "intruder";
  const line = look === "intruder" || look === "missing" ? "stroke-alarm" : "stroke-bottle";
  return (
    <svg viewBox="0 0 44 62" className="block w-full" aria-hidden>
      <rect x="1.5" y="1.5" width="41" height="59" rx="5" strokeWidth="2" strokeDasharray={someone ? undefined : "5 4"}
        className={`${line} ${someone ? "fill-linen" : "fill-linen/30"}`} />
      <rect x="8" y="6" width="28" height="13" rx="4" className={someone ? "fill-paint" : "fill-bottle/10"} />
      {someone && (
        <>
          <circle cx="22" cy="13.5" r="6" className={look === "intruder" ? "fill-alarm" : "fill-bottle"} />
          <path d="M3 27 Q22 20 41 27 V55 Q41 59 37 59 H7 Q3 59 3 55 Z" className={look === "intruder" ? "fill-alarm" : "fill-blanket"} />
          <path d="M3 27 Q22 20 41 27 V32 Q22 25 3 32 Z" className="fill-linen" />
        </>
      )}
    </svg>
  );
}

function Sign({ title, value, note, alarm = false }: { title: string; value: string; note: string; alarm?: boolean }) {
  return (
    <div className={`rounded-md border-2 bg-linen p-1 transition-colors duration-300 ${alarm ? "border-alarm" : "border-bottle"}`}>
      <div className={`rounded border px-5 pt-3 pb-4 transition-colors duration-300 ${alarm ? "border-alarm/50" : "border-bottle/30"}`}>
        <p className="text-xl leading-tight">{title}</p>
        <p key={value} className={`appear flex h-36 items-center font-sign leading-none ${value.length > 3 ? "text-[5.4rem]" : "text-[9.5rem]"} ${alarm ? "text-alarm" : "text-ink"}`}>
          {value}
        </p>
        <p className="min-h-[3.4em] text-lg leading-snug text-quiet">{note}</p>
      </div>
    </div>
  );
}

export function Ward({ report, bugs }: { report: Report; bugs: Bug[] | null }) {
  const [picked, setPicked] = useState<string | null>(null);
  const bug = bugs?.find((b) => b.key === picked);
  const answer = report.answer === null ? "No answer" : String(report.answer);
  const patients = report.answer ?? 0;
  const right = report.twins.filter((t) => t.right).length;
  const problem = bug ? bug.problems[0] : report.problems[0]; // without a planted bug, there is only one if the run itself failed
  const caught = problem ? readProblem(problem, report.twins) : null;
  const look: Look = !caught ? "empty" : caught.kind === "intruder" || caught.kind === "count" ? "intruder" : "missing";
  const inARow = Math.max(11, Math.ceil(Math.min(patients, MOST_BEDS) / 6)); // 66 patients fill six rows of eleven, so the 67th bed stands alone

  return (
    <section className="bg-[linear-gradient(var(--wall)_0_46%,var(--bottle)_46%_calc(46%_+_4px),var(--paint)_calc(46%_+_4px))] px-6 pt-5 pb-10 lg:px-12">
      <h1 className="font-sign text-5xl leading-none sm:text-6xl xl:text-7xl">
        {report.answer !== null
          ? `${report.answer} patients match. If a ${place(report.answer + 1)} shows up, the answer is blocked.`
          : report.status === "refused" ? "Fewer than 10 patients match, so the number stays hidden." : "This run failed its own test, so there is no answer."}
      </h1>
      <p className="mt-2 max-w-[120ch] text-lg leading-snug">{report.question}</p>

      <div className="mt-5 grid items-start gap-x-10 gap-y-8 lg:grid-cols-[19rem_minmax(0,1fr)_24rem]">
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-1" aria-live="polite">
          <Sign title="An ordinary pipeline prints" value={!bug || bug.same_number ? answer : "Wrong"}
            note={!bug ? "It cannot tell whether that is right." : bug.same_number ? "The same number. Nobody notices." : "We keep that number to ourselves. Next to the right one, it could give a small group away."} />
          <Sign title="This one prints" value={bug ? "No answer" : answer} alarm={Boolean(caught)}
            note={caught ? `Blocked. ${(bug ?? report).problems.length === 1 ? "One check" : `${(bug ?? report).problems.length} checks`} failed.` : `All ${right} hidden twins came out right.`} />
        </div>

        {/* wide enough for the beds, but never so wide that the last bed drops off the screen */}
        <ol className="grid w-full gap-x-2 gap-y-2.5 justify-self-center rounded-md bg-[#eef3ee] p-4 sm:gap-x-3 lg:max-w-[max(34rem,calc((100svh_-_13.5rem)*1.18))] xl:px-6"
          style={{ gridTemplateColumns: `repeat(${inARow}, minmax(0, 1fr))` }}>
          {Array.from({ length: Math.min(patients, MOST_BEDS) }, (_, n) => (
            <li key={n} aria-hidden>
              <Bed look="asleep" />
            </li>
          ))}
          <li key={picked ?? "none"} className={`col-start-1 ${look === "intruder" ? "wheel-in" : "appear"}`} aria-hidden>
            <Bed look={look} />
          </li>
          <li key={`${picked} words`} className="col-[2/-1] self-center pl-2 text-xl leading-snug">
            {caught ? (
              <div className="appear-late">
                <p className="font-bold text-alarm">{caught.twin ? `A twin gave it away: “${caught.twin}”` : "The twins do not add up"}</p>
                <p>{sentence(caught.wrong)}.</p>
              </div>
            ) : (
              <p>{report.answer === null ? "Small groups are never shown." : `Bed ${patients + 1} is empty, as it should be.`}</p>
            )}
          </li>
        </ol>

        <div className="rounded-md bg-linen p-4 lg:max-h-[calc(100svh_-_13rem)] lg:overflow-y-auto">
          <p className="text-xl font-bold" id="break">Break it on purpose</p>
          {bugs ? (
            <>
              <p className="mb-2 leading-snug text-quiet">Pick a mistake. {bugs.filter((b) => b.same_number).length} of these {bugs.length} do not change the number.</p>
              <div role="radiogroup" aria-labelledby="break">
                {[null, ...bugs].map((b) => (
                  <label key={b?.key ?? "none"} className="flex cursor-pointer items-baseline justify-between gap-3 rounded px-2 py-[3px] leading-tight hover:bg-paint/60 has-checked:bg-bottle has-checked:text-linen has-focus-visible:outline-3 has-focus-visible:outline-bottle">
                    <input type="radio" name="bug" className="sr-only" checked={(b?.key ?? null) === picked} onChange={() => setPicked(b?.key ?? null)} />
                    <span>{b ? sentence(b.what) : "No mistake"}</span>
                    {b?.same_number && <span className="shrink-0 text-sm">still {b.number_in_public ?? "the same"}</span>}
                  </label>
                ))}
              </div>
            </>
          ) : (
            <p className="mt-2 leading-snug">Run <code>python run.py your-folder --break all</code> to plant 23 mistakes in this data, one at a time.</p>
          )}
        </div>
      </div>
    </section>
  );
}
