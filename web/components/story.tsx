"use client";

import { useEffect, useState } from "react";
import type { Bug, Report, SavedAnswers } from "@/lib/run";
import { Ask } from "./ask";
import { BadRows } from "./bad-rows";
import { BreakIt } from "./break-it";
import { Count } from "./count";
import { Hero } from "./hero";
import { Journey } from "./journey";
import { Limit } from "./limit";
import { Lamp } from "./moving";
import { Patch } from "./sewn";
import { TwinPairs } from "./twin-pairs";

/** Shows a saved run. If the page is opened from the Python server, it shows that server's last run instead. */
export function Story({ savedReport, savedBugs, savedAnswers }: { savedReport: Report; savedBugs: Bug[]; savedAnswers: SavedAnswers }) {
  const [report, setReport] = useState(savedReport);
  const [bugs, setBugs] = useState<Bug[] | null>(savedBugs);
  const [live, setLive] = useState(false);

  useEffect(() => {
    const read = async (name: string) => {
      const reply = await fetch(`/api/${name}`);
      if (!reply.ok) throw new Error(name);
      return reply.json();
    };
    read("report").then((fresh: Report) => {
      setReport(fresh);
      setLive(true);
      // the saved bugs belong to the official data, so they only fit a run with the same question and answer
      const same = fresh.question === savedReport.question && fresh.answer === savedReport.answer;
      read("bugs").then(setBugs).catch(() => setBugs(same ? savedBugs : null));
    }).catch(() => {});
  }, [savedReport, savedBugs]);

  return (
    <>
      <Lamp />
      <main className="overflow-x-clip">
        <Hero report={report} official={report.question === savedReport.question} />
        <Journey report={report} />
        <TwinPairs report={report} />
        <BreakIt report={report} bugs={bugs} />
        <BadRows />
        {report.files && <Count report={report} />}
        <Ask live={live} saved={savedAnswers} />
        <Limit />
      </main>
      <footer className="px-5 pb-10 sm:px-10 lg:px-[4vw]">
        <Patch className="px-7 py-6 text-lg leading-snug">
          Nobody in this data is real. It is the{" "}
          <a className="underline underline-offset-4" href="https://synthea.mitre.org/downloads">Coherent Data Set</a> by MITRE,{" "}
          <a className="underline underline-offset-4" href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>. {live ? "You are looking at your own last run" : "Saved from a run on the official data"},{" "}
          {new Date(report.finished).toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric" })}. The code is{" "}
          <a className="underline underline-offset-4" href="https://github.com/mithileshofficial06/the-67th-patient">on GitHub</a>.
        </Patch>
      </footer>
    </>
  );
}
