"use client";

import { type FormEvent, useEffect, useState } from "react";
import { whole } from "@/lib/run";

type Choices = {
  diagnoses: { code: string; name: string; patients: number }[];
  drugs: { drug: string; patients: number }[];
  labs: { code: string; name: string; unit: string | null; patients: number }[];
};
type Answer = { status: "counted" | "refused" | "withheld"; patients: number | null; twins: number; reason?: string };

const field = "mt-1 block w-full rounded border-2 border-bottle/40 bg-linen px-3 py-2 disabled:opacity-60";

export function Ask({ live }: { live: boolean }) {
  const [choices, setChoices] = useState<Choices | null>(null);
  const [lab, setLab] = useState("");
  const [answer, setAnswer] = useState<Answer | string | null>(null);
  const [asking, setAsking] = useState(false);

  useEffect(() => {
    if (live) fetch("/api/choices").then((reply) => (reply.ok ? reply.json() : null)).then(setChoices).catch(() => {});
  }, [live]);

  async function ask(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const query = new URLSearchParams();
    for (const name of ["diagnosis", "drug", "lab"]) if (form.get(name)) query.set(name, String(form.get(name)));
    if (form.get("lab")) query.set(String(form.get("side")), String(form.get("limit")));
    setAsking(true);
    try {
      const reply = await fetch(`/api/count?${query}`);
      const body = await reply.json();
      setAnswer(reply.ok ? body : typeof body.detail === "string" ? `Cannot ask that: ${body.detail}.` : "That is not a number.");
    } catch {
      setAnswer("The Python server is not answering. Is it still running?");
    }
    setAsking(false);
  }

  const unit = choices?.labs.find((l) => l.code === lab)?.unit;
  return (
    <section className="bg-paint px-6 py-16 lg:px-12">
      <h2 className="font-sign text-5xl leading-none sm:text-6xl">Ask the clean data</h2>
      <p className="mt-4 max-w-[70ch] text-lg">
        You get a count and nothing else. Under 10 patients you get a refusal, and nine patients look the same as none.
        Every question is first asked in an empty hospital where only the twins live.
      </p>
      <div className="mt-8 grid gap-10 lg:grid-cols-[minmax(0,1fr)_24rem]">
        <form onSubmit={ask}>
          <fieldset disabled={!choices} className="grid gap-5 sm:grid-cols-2">
            <label>Diagnosis
              <select name="diagnosis" className={field}>
                <option value="">Any</option>
                {choices?.diagnoses.map((d) => <option key={d.code} value={d.code}>{d.name ?? d.code}</option>)}
              </select>
            </label>
            <label>Drug
              <select name="drug" className={field}>
                <option value="">Any</option>
                {choices?.drugs.filter((d) => d.drug !== "other").map((d) => <option key={d.drug}>{d.drug}</option>)}
              </select>
            </label>
            <label>Lab test
              <select name="lab" value={lab} onChange={(event) => setLab(event.target.value)} className={field}>
                <option value="">Any</option>
                {choices?.labs.map((l) => <option key={l.code} value={l.code}>{l.name ?? l.code}</option>)}
              </select>
            </label>
            {lab && <div className="grid grid-cols-2 gap-3">
              <label>Result
                <select name="side" className={field}>
                  <option value="above">above</option>
                  <option value="at_least">at least</option>
                  <option value="below">below</option>
                </select>
              </label>
              <label>{unit ? `Limit in ${unit}` : "Limit"}
                <input name="limit" inputMode="decimal" required className={field} />
              </label>
            </div>}
            <button disabled={asking} className="rounded bg-bottle px-6 py-3 text-lg font-bold text-linen hover:bg-ink disabled:opacity-60 sm:col-start-1 sm:w-fit">
              {asking ? "Counting" : "Count patients"}
            </button>
          </fieldset>
          {!live && <p className="mt-6 max-w-[60ch] text-lg">This copy of the page has no patients behind it. Run the project on your computer with <code>--serve</code>, and the form works.</p>}
        </form>
        <div className="min-h-48 rounded-md bg-linen p-6" aria-live="polite">
          {answer === null && <p className="text-quiet">The answer appears here.</p>}
          {typeof answer === "string" && <p className="text-lg">{answer}</p>}
          {answer !== null && typeof answer !== "string" && (
            <div className="appear">
              <p className={`font-sign text-8xl leading-none ${answer.status === "counted" ? "" : "text-alarm"}`}>
                {answer.status === "counted" ? whole(answer.patients!) : answer.status === "refused" ? "Refused" : "Blocked"}
              </p>
              <p className="mt-3 text-lg">{answer.reason ?? "patients match."}</p>
              {answer.status !== "withheld" && <p className="mt-2 text-quiet">{answer.twins} twins were asked first. All came out right.</p>}
            </div>
          )}
        </div>
      </div>
    </section>
  );
}
