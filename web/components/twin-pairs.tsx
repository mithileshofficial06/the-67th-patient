"use client";

import { useState } from "react";
import { type Report, sentence } from "@/lib/run";
import { Band, Bars } from "./band";
import { Mark } from "./moving";
import { Patch } from "./sewn";
import { Stitched } from "./stitched";

const PAIRS = [
  { about: "Age", counted: /^turns \d+ on/, not: /^one day short/, why: "Day one is the day somebody starts the drug. Their birthdays are one day apart, and that one day decides." },
  { about: "Limit", counted: /^result is 5\.8%/, not: /^result is 5\.7%/, why: "The question says above 5.7. Exactly 5.7 is not above." },
  { about: "Unit", counted: /which is 5\.72%/, not: /which is 5\.63%/, why: "Some labs use another unit. The result has to be converted before anyone can compare it." },
  { about: "Midnight", counted: /past midnight/, not: /later the same day/, why: "Only a blood test on a later day counts. Ten minutes are enough if midnight lies between." },
  { about: "Illness", counted: /^diagnosed years later/, not: /^only has/, why: "Any date is fine. Another illness with a similar name is not." },
  { about: "Drug", counted: /no stop date/, not: /^never took/, why: "A blank stop date means that the patient is still taking it." },
  { about: "Files", counted: /three times/, not: /^not in patients/, why: "Repeated rows must not hide a patient, and an unknown patient must not slip in." },
];

export function TwinPairs({ report }: { report: Report }) {
  const find = (words: RegExp) => report.twins.find((twin) => words.test(twin.name))?.name;
  const pairs = PAIRS.map((pair) => ({ ...pair, counted: find(pair.counted), not: find(pair.not) })).filter((pair) => pair.counted && pair.not);
  const [about, setAbout] = useState("Age");
  const pair = pairs.find((p) => p.about === about) ?? pairs[0];
  return (
    <section className="px-5 py-24 sm:px-10 lg:px-[4vw]" id="twins">
      <Stitched text="One small difference" className="text-[clamp(3rem,7vw,7.5rem)] leading-none" />
      <p className="mt-5 max-w-[68ch] text-xl leading-snug text-mint lg:text-[1.45rem]">
        Our made-up patients sit right at the edge of the rules. These two are the same except for one small thing, so we call them twins.
        One must be counted, the other must not. A program with a mistake in it mixes them up.
      </p>
      {pair && (
        <div className="mt-10 grid gap-x-[4vw] gap-y-8 lg:grid-cols-[13rem_minmax(0,1fr)]">
          <div role="group" aria-label="What makes the difference" className="flex flex-wrap gap-x-6 gap-y-1 lg:block">
            <p className="w-full pb-2 text-lg leading-tight text-mint">Pick the difference</p>
            {pairs.map((p) => (
              <button key={p.about} aria-pressed={p === pair} onClick={() => setAbout(p.about)}
                className="group flex cursor-pointer items-center gap-3 py-1.5 text-left font-tall text-2xl leading-none font-extrabold lg:text-3xl">
                <Stud shut={p === pair} />
                <span className="underline-offset-6 group-hover:underline">{p.about}</span>
              </button>
            ))}
          </div>
          <div key={pair.about} aria-live="polite" className="lg:-mt-3">
            {[{ name: pair.counted!, yes: true }, { name: pair.not!, yes: false }].map(({ name, yes }, n) => (
              <div key={name} className="grid items-center gap-x-6 lg:grid-cols-[minmax(0,1fr)_15.5rem]">
                <div className="slide-in" style={{ animationDelay: `${n * 130}ms` }}>
                  <Band pink>
                    <div className="flex h-full items-center gap-[3cqw]">
                      <Bars of={name} className="h-[62cqh] w-[11cqw] shrink-0" />
                      <p className={`leading-[1.05] font-bold ${name.length > 44 ? "text-[33cqh]" : "text-[46cqh]"}`}>{sentence(name)}</p>
                    </div>
                  </Band>
                </div>
                <p className="appear flex items-center gap-4 font-tall text-3xl leading-[0.95] font-extrabold max-lg:mb-6 max-lg:justify-center lg:text-4xl" style={{ animationDelay: `${500 + n * 130}ms` }}>
                  <Mark yes={yes} wait={900 + n * 350} />{yes ? "Must be counted" : "Must not be counted"}
                </p>
              </div>
            ))}
            <p className="appear mt-4 max-w-[60ch] text-xl leading-snug lg:text-2xl" style={{ animationDelay: "700ms" }}>{pair.why}</p>
          </div>
        </div>
      )}
      <details className="group mt-10">
        <summary className="tag quiet cursor-pointer list-none"><span className="group-open:hidden">Show all {report.twins.length}</span><span className="hidden group-open:inline">Hide the list</span></summary>
        <Patch className="mt-5 grid gap-x-12 px-7 py-7 md:grid-cols-2">
          {[true, false].map((counted) => (
            <div key={String(counted)}>
              <h3 className="font-tall text-3xl font-extrabold">{counted ? "Must be counted" : "Must not be counted"}</h3>
              <ul className="mt-2 divide-y divide-drape/20 text-lg">
                {report.twins.filter((twin) => twin.should_count === counted).map((twin) => (
                  <li key={twin.name} className={`py-1.5 leading-tight ${twin.right ? "" : "font-bold text-rose"}`}>{sentence(twin.name)}{!twin.right && `: ${twin.wrong}`}</li>
                ))}
              </ul>
            </div>
          ))}
        </Patch>
      </details>
    </section>
  );
}

/** A press stud. Pink and shut means chosen. */
export function Stud({ shut, className = "size-10" }: { shut: boolean; className?: string }) {
  return (
    <span className={`relative inline-block shrink-0 ${className}`} aria-hidden>
      {["open", "shut"].map((state) => (
        // eslint-disable-next-line @next/next/no-img-element -- exported as plain files
        <img key={state} src={`/art/stud-${state}.webp`} alt="" className={`absolute inset-0 size-full transition-[opacity,scale] duration-150 ${(state === "shut") === shut ? "scale-100 opacity-100" : `opacity-0 ${state === "shut" ? "scale-125" : ""}`}`} />
      ))}
    </span>
  );
}
