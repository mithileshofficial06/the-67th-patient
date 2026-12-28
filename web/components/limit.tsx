import { Stitched } from "./stitched";

/** How several allowed answers together can still reveal one person, with made-up numbers. */
export function Limit() {
  return (
    <section id="limit" className="px-5 py-24 sm:px-10 lg:px-[4vw]">
      <Stitched text="One weak spot is left" className="text-[clamp(3rem,7vw,7.5rem)] leading-none" />
      <p className="mt-5 max-w-[64ch] text-xl leading-snug text-mint lg:text-[1.45rem]">
        Somebody clever could still find one patient, with two questions that are both allowed. Here is how, so that nobody trusts this program more than they should.
      </p>
      <div className="mt-8 grid gap-x-[5vw] gap-y-10 lg:grid-cols-[minmax(0,54fr)_minmax(0,40fr)]">
        <dl>
          {[["How many have diabetes and a result above 8.9?", "41", false], ["How many have diabetes and a result above 9.0?", "40", false], ["Take one from the other: exactly one patient has 9.0", "1", true]].map(([question, count, person], n) => (
            <div key={String(question)} className={`grid grid-cols-[minmax(0,1fr)_9rem] items-center gap-6 border-cotton/40 py-3 ${person ? "border-t-4" : "border-t"}`}>
              <dt className={`text-xl leading-snug lg:text-2xl ${person ? "font-bold" : ""}`}>{question}</dt>
              <dd><Stitched as="span" text={String(count)} pink={Boolean(person)} seconds={0.9} wait={n * 1.1} oneLine className="block text-[7rem] leading-none [&_canvas]:ml-auto!" /></dd>
            </div>
          ))}
        </dl>
        <div className="max-w-[56ch] space-y-5 text-xl leading-relaxed text-mint">
          <p>Both groups are large, so both answers are allowed. But together they give away one person&apos;s test result. The numbers here are made up. We tried it on our own program, and it works.</p>
          <p>A real hospital would have to remember who asked what, refuse a question that is almost the same as an earlier one, and round its numbers. This version does none of that yet.</p>
        </div>
      </div>
    </section>
  );
}
