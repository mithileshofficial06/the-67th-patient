import { Stitched } from "./stitched";

/** The written explanation from the brief, with made-up numbers. */
export function Limit() {
  return (
    <section id="limit" className="px-5 py-24 sm:px-10 lg:px-[4vw]">
      <Stitched text="What it cannot stop" className="text-[clamp(3rem,7vw,7.5rem)] leading-none" />
      <div className="mt-8 grid gap-x-[5vw] gap-y-10 lg:grid-cols-[minmax(0,54fr)_minmax(0,40fr)]">
        <dl>
          {[["Diabetes, and an HbA1c above 8.9", "41", false], ["Diabetes, and an HbA1c above 9.0", "40", false], ["So exactly one patient has 9.0", "1", true]].map(([question, count, person]) => (
            <div key={String(question)} className={`grid grid-cols-[minmax(0,1fr)_9rem] items-center gap-6 border-cotton/40 py-3 ${person ? "border-t-4" : "border-t"}`}>
              <dt className={`text-xl leading-snug lg:text-2xl ${person ? "font-bold" : ""}`}>{question}</dt>
              <dd><Stitched as="span" text={String(count)} pink={Boolean(person)} seconds={0.9} oneLine className="block text-[7rem] leading-none [&_canvas]:ml-auto!" /></dd>
            </div>
          ))}
        </dl>
        <div className="max-w-[56ch] space-y-5 text-xl leading-relaxed text-mint">
          <p>Both questions are allowed, because both groups are large. Subtract them, and one person is left. These numbers are made up, but we tried it on our own API and it works.</p>
          <p>Refusing small counts protects single answers, not a series of them. A real hospital should also remember what each researcher has asked, refuse a question whose group differs from an earlier one by fewer than 10 people, and round its counts. This version does none of that.</p>
        </div>
      </div>
    </section>
  );
}
