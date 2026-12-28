"use client";

import { useEffect, useState } from "react";
import type { Bug, Report } from "@/lib/run";
import { Ask } from "./ask";
import { Books } from "./books";
import { Subtract } from "./subtract";
import { TwinList } from "./twin-list";
import { Ward } from "./ward";

/** Shows a saved run. If the page is opened from the Python server, it shows that server's last run instead. */
export function Story({ savedReport, savedBugs }: { savedReport: Report; savedBugs: Bug[] }) {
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
      <header className="flex items-baseline justify-between px-6 pt-5 lg:px-12">
        <p className="font-sign text-3xl leading-none">The 67th Patient</p>
        <a className="underline decoration-bottle/40 underline-offset-4 hover:decoration-bottle" href="https://github.com/mithileshofficial06/the-67th-patient">
          Code on GitHub
        </a>
      </header>
      <main>
        <Ward report={report} bugs={bugs} />
        <TwinList twins={report.twins} />
        {report.files && <Books report={report} />}
        <Ask live={live} />
        <Subtract />
      </main>
      <footer className="border-t border-bottle/25 px-6 py-8 text-quiet lg:px-12">
        Nobody in this data is real. It is the{" "}
        <a className="underline underline-offset-4" href="https://synthea.mitre.org/downloads">Coherent Data Set</a> by MITRE,{" "}
        <a className="underline underline-offset-4" href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>. {live ? "You are looking at your own last run" : "Saved from a run on the official data"},{" "}
        {new Date(report.finished).toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric" })}.
      </footer>
    </>
  );
}
