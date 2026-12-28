import { place, type Report, whole } from "@/lib/run";
import { Band, Bars } from "./band";
import { NeedleOnThread, Patch } from "./sewn";
import { Stitched } from "./stitched";

/** The official question, for people who do not work in a hospital. */
const PLAIN = "How many adults with type 2 diabetes had high blood sugar after they started the drug metformin?";

export function Hero({ report, official }: { report: Report; official: boolean }) {
  const { answer, status } = report;
  const next = answer === null ? "10th" : place(answer + 1);
  const patients = report.files?.find(({ file }) => file === "patients.csv")?.rows;
  return (
    <section className="relative grid min-h-svh grid-rows-[auto_auto_1fr] overflow-x-clip px-5 pt-5 sm:px-10 lg:px-[4vw]">
      <header className="flex items-center justify-between gap-6">
        <p className="patch px-4 pt-1.5 pb-1 font-tall text-2xl leading-none font-extrabold">The 67th Patient</p>
        <nav className="flex gap-7 text-lg font-semibold">
          <a className="hidden underline-offset-6 hover:underline sm:block" href="#story">How it works</a>
          <a className="hidden underline-offset-6 hover:underline sm:block" href="#break">Break it</a>
          <a className="hidden underline-offset-6 hover:underline sm:block" href="#ask">Ask it</a>
          <a className="underline-offset-6 hover:underline" href="https://github.com/mithileshofficial06/the-67th-patient">Code</a>
        </nav>
      </header>

      <div className="appear mt-[clamp(1.6rem,4.4svh,3.2rem)]">
        <p className="text-lg text-mint lg:text-[clamp(1.1rem,1.35vw,1.7rem)]">{patients ? `We asked the files of ${whole(patients)} patients one question:` : "The question:"}</p>
        <p className="mt-1 max-w-[30em] font-tall text-[clamp(1.85rem,min(3.7vw,6.8svh),4.6rem)] leading-[1.02] font-extrabold text-balance">{official ? PLAIN : report.question}</p>
      </div>

      <div className="grid content-center gap-x-[4vw] gap-y-6 py-6 lg:grid-cols-[minmax(0,30fr)_minmax(0,62fr)]">
        <div className="self-center">
          <Stitched as="p" text={answer === null ? (status === "refused" ? "< 10" : "none") : String(answer)} oneLine seconds={2.4} wait={0.4}
            className="text-[min(46vw,58svh)] leading-none lg:text-[min(32vw,56svh)]" />
          <NeedleOnThread wait={3} className="mt-[-5.4vw] mb-[-3vw] ml-[8%] hidden w-[72%] -scale-x-100 lg:block" />
        </div>
        <div className="relative self-center">
          <h1 className="font-tall text-[clamp(2.7rem,min(6.6vw,11.6svh),8rem)] leading-[0.93] font-extrabold text-balance">
            {answer !== null ? <>{answer} patients. <span className="block text-[#ff7ba6]">But is that right?</span></>
              : status === "refused" ? "Fewer than 10 patients match, so the number stays hidden." : "This run failed its own test, so there is no answer."}
          </h1>
          <p className="mt-[clamp(0.8rem,2svh,1.25rem)] max-w-[60ch] text-xl leading-snug lg:text-[clamp(1.15rem,1.3vw,1.6rem)]">
            A program can have a mistake in it and still print the right number. So we hide {report.twins.length} made-up patients among the
            real ones, every time it runs. We know which of them must be counted. If a single one comes out wrong, you get no answer.
          </p>
          <div className="mt-[clamp(1.1rem,2.6svh,1.75rem)] flex flex-wrap gap-4">
            <a className="tag" href="#story">See how it works</a>
            <a className="tag quiet" href="#break">Try to break it</a>
          </div>
          <Patch className="mt-[clamp(1.2rem,3svh,2rem)] max-w-[44em] px-6 py-4 text-base leading-snug lg:text-[clamp(0.95rem,0.92vw,1.1rem)]">
            <b>In the exact words of the task:</b> {report.question}
            {official && " HbA1c is a blood test that shows the average blood sugar of the last two to three months."}
          </Patch>
        </div>
      </div>

      <div className="peek pointer-events-none absolute right-[-28vw] bottom-[4.4vw] hidden w-[44vw] lg:block" aria-hidden>
        <Band pink>
          <div className="flex h-full items-center gap-[4cqw]">
            <p className="font-tall text-[78cqh] leading-none font-extrabold">{next.replace(/\D/g, "")}</p>
            <p className="text-[30cqh] leading-[1.02] font-bold">Who is<br />this?</p>
            <Bars of={next} className="h-[62cqh] w-[17cqw]" />
          </div>
        </Band>
      </div>
    </section>
  );
}
