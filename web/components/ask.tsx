"use client";

import { type FormEvent, useEffect, useRef, useState } from "react";
import { flushSync } from "react-dom";
import { type Answer, type Choices, type SavedAnswers, whole } from "@/lib/run";
import { Patch } from "./sewn";
import { Stitched } from "./stitched";

const EXAMPLES: { name: string; ask: Record<string, string> }[] = [
  { name: "Diabetes", ask: { diagnosis: "44054006" } },
  { name: "Takes metformin", ask: { drug: "metformin" } },
  { name: "Blood sugar above 9", ask: { lab: "4548-4", side: "above", limit: "9" } },
];

const field = "mt-1 block w-full rounded border-2 border-drape/45 bg-white px-3 py-2 font-normal disabled:opacity-60";

/** Without a server there are saved answers only: the examples, and how many patients have one illness or take one drug. */
function lookUp(query: URLSearchParams, saved: SavedAnswers): Answer | string {
  if (saved.examples[query.toString()]) return saved.examples[query.toString()];
  const asked = [...query];
  if (asked.length === 0) return "Pick an illness, a drug or a lab test first.";
  const [name, value] = asked[0];
  const found = asked.length > 1 ? undefined : name === "diagnosis" ? saved.choices.diagnoses.find((d) => d.code === value) : saved.choices.drugs.find((d) => d.drug === value);
  return found ? { status: "counted", patients: found.patients } : "This page only has saved answers, for one illness or one drug at a time. Run the project on your computer, and you can ask this too.";
}

export function Ask({ live, saved }: { live: boolean; saved: SavedAnswers }) {
  const [fresh, setFresh] = useState<Choices | null>(null);
  const [lab, setLab] = useState("");
  const [answer, setAnswer] = useState<Answer | string | null>(null);
  const [asking, setAsking] = useState(false);
  const paper = useRef<HTMLFormElement>(null);

  useEffect(() => {
    if (live) fetch("/api/choices").then((reply) => (reply.ok ? reply.json() : null)).then(setFresh).catch(() => {});
  }, [live]);

  async function ask(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const query = new URLSearchParams();
    for (const name of ["diagnosis", "drug", "lab"]) if (form.get(name)) query.set(name, String(form.get(name)));
    if (form.get("lab")) query.set(String(form.get("side")), String(form.get("limit")));
    if (!live) return setAnswer(lookUp(query, saved));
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

  /** Fills in the form like a person would, and presses the button. */
  function show(example: Record<string, string>) {
    const form = paper.current!;
    form.reset();
    flushSync(() => setLab(example.lab ?? ""));
    for (const [name, value] of Object.entries(example)) (form.elements.namedItem(name) as HTMLInputElement | HTMLSelectElement).value = value;
    form.requestSubmit();
  }

  const choices = live ? fresh : saved.choices;
  const examples = EXAMPLES.filter(({ ask }) => choices && (!ask.diagnosis || choices.diagnoses.some((d) => d.code === ask.diagnosis)) && (!ask.drug || choices.drugs.some((d) => d.drug === ask.drug)) && (!ask.lab || choices.labs.some((l) => l.code === ask.lab)));
  const unit = choices?.labs.find((l) => l.code === lab)?.unit;
  const counted = answer !== null && typeof answer !== "string" ? answer : null;
  return (
    <section id="ask" className="px-5 py-24 sm:px-10 lg:px-[4vw]">
      <Stitched text="Ask your own question" className="text-[clamp(3rem,7vw,7.5rem)] leading-none" />
      <p className="mt-5 max-w-[70ch] text-xl leading-snug text-mint lg:text-[1.45rem]">
        Pick an illness, a drug or a lab test, and press the button. You get a number and nothing else: no names, no files.
        If fewer than 10 patients match, the program refuses, because a small number could point at somebody.
      </p>
      <div className="mt-10 grid items-start gap-x-[4vw] gap-y-10 lg:grid-cols-[minmax(0,50fr)_minmax(0,44fr)]">
        <Patch className="px-6 py-7 sm:px-9">
          {examples.length > 0 && (
            <div className="mb-6 flex flex-wrap items-center gap-x-3 gap-y-2 border-b-2 border-dashed border-drape/30 pb-6 text-lg font-semibold">
              <span>Try one:</span>
              {examples.map(({ name, ask }) => (
                <button key={name} type="button" disabled={asking} onClick={() => show(ask)} className="cursor-pointer rounded-full border-2 border-drape px-4 py-1.5 leading-tight transition-colors hover:bg-drape hover:text-cotton">{name}</button>
              ))}
            </div>
          )}
          <form ref={paper} onSubmit={ask}>
            <fieldset disabled={!choices} className="grid gap-5 text-lg font-semibold sm:grid-cols-2">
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
              <button disabled={asking} className="tag cursor-pointer sm:col-start-1 sm:w-fit">{asking ? "Asking" : "Count patients"}</button>
            </fieldset>
            {!live && <p className="mt-6 max-w-[60ch] text-lg leading-snug">This page has no patients behind it, only saved answers: one illness or one drug at a time. <a className="underline underline-offset-4" href="https://github.com/mithileshofficial06/the-67th-patient#run-it">Run the project on your computer</a>, and you can ask anything.</p>}
          </form>
        </Patch>
        <div aria-live="polite" className="min-h-[21rem]">
          <ol className="space-y-1.5 text-xl leading-snug lg:text-2xl">
            {["First we ask our made-up patients only, because we know their answers.", "If they all come out right, we count the real patients.", "Fewer than 10? Then the number stays hidden."].map((text, n) => (
              <li key={text} className="flex gap-3"><span className="grid size-[1.45em] shrink-0 place-items-center rounded-full bg-cotton font-tall text-[0.85em] font-extrabold text-drape">{n + 1}</span>{text}</li>
            ))}
          </ol>
          {typeof answer === "string" && <p className="appear mt-8 text-2xl font-bold">{answer}</p>}
          {counted && (
            <>
              <Stitched as="p" text={counted.status === "counted" ? whole(counted.patients!) : counted.status === "refused" ? "Refused" : "Blocked"} pink={counted.status !== "counted"} seconds={1.1} oneLine className="mt-7 min-h-[9rem] text-[10rem] leading-none" />
              <p key={JSON.stringify(counted)} className="appear mt-2 text-xl leading-snug">{counted.reason ?? "patients match."}{counted.status !== "withheld" && (counted.twins ? ` We asked ${counted.twins} made-up patients first, and all came out right.` : " Saved from the run on the official data.")}</p>
            </>
          )}
        </div>
      </div>
    </section>
  );
}
