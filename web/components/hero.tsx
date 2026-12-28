import { place, type Report } from "@/lib/run";
import { Band, Bars } from "./band";
import { NeedleOnThread, Patch } from "./sewn";
import { Stitched } from "./stitched";

export function Hero({ report }: { report: Report }) {
  const { answer, status } = report;
  const next = answer === null ? "10th" : place(answer + 1);
  return (
    <section className="relative grid min-h-svh grid-rows-[auto_1fr] overflow-x-clip px-5 pt-5 sm:px-10 lg:px-[4vw]">
      <header className="flex items-center justify-between gap-6">
        <p className="patch px-4 pt-1.5 pb-1 font-tall text-2xl leading-none font-extrabold">The 67th Patient</p>
        <nav className="flex gap-7 text-lg font-semibold">
          <a className="hidden underline-offset-6 hover:underline sm:block" href="#story">How it works</a>
          <a className="hidden underline-offset-6 hover:underline sm:block" href="#break">Break it</a>
          <a className="hidden underline-offset-6 hover:underline sm:block" href="#ask">Ask it</a>
          <a className="underline-offset-6 hover:underline" href="https://github.com/mithileshofficial06/the-67th-patient">Code</a>
        </nav>
      </header>

      <div className="grid content-center gap-x-[4vw] gap-y-8 py-8 lg:grid-cols-[minmax(0,34fr)_minmax(0,58fr)]">
        <div className="self-center">
          <Stitched as="p" text={answer === null ? (status === "refused" ? "< 10" : "none") : String(answer)} oneLine seconds={2.6}
            className="text-[min(46vw,58svh)] leading-none lg:text-[min(36vw,64svh)]" />
          <NeedleOnThread className="mt-[-6.4vw] mb-[-4vw] ml-[8%] hidden w-[76%] -scale-x-100 lg:block" />
        </div>
        <div className="relative self-center">
          <h1 className="font-tall text-[clamp(2.7rem,min(6.2vw,11.4svh),7.6rem)] leading-[0.93] font-extrabold text-balance">
            {answer !== null ? <>{answer} patients match. If a <span className="text-[#ff7ba6]">{next}</span> shows up, the answer is blocked.</>
              : status === "refused" ? "Fewer than 10 patients match, so the number stays hidden." : "This run failed its own test, so there is no answer."}
          </h1>
          <p className="mt-[clamp(0.8rem,2svh,1.25rem)] max-w-[56ch] text-xl leading-snug text-mint lg:text-[clamp(1.1rem,1.21vw,1.45rem)]">
            A pipeline can be broken and still print the right number. So this one hides made-up patients among the real ones, in every run.
            We know who must be counted. If one of them comes out wrong, you get no answer.
          </p>
          <div className="mt-[clamp(1.1rem,2.6svh,1.75rem)] flex flex-wrap gap-4">
            <a className="tag" href="#story">Follow one patient</a>
            <a className="tag quiet" href="#break">Break it yourself</a>
          </div>
          <Patch className="mt-[clamp(1.2rem,3svh,2rem)] max-w-[min(41rem,36em)] px-6 py-4 text-lg leading-snug lg:text-[clamp(1rem,0.94vw,1.125rem)]">
            <b>The question:</b> {report.question}
          </Patch>
        </div>
      </div>

      <div className="pointer-events-none absolute right-[-15vw] bottom-[-2.4vw] 2xl:bottom-[0.2vw] hidden w-[56vw] rotate-[-5deg] lg:block" aria-hidden>
        <Band pink>
          <div className="flex h-full items-center gap-[4cqw]">
            <Bars of={next} className="h-[62cqh] w-[17cqw]" />
            <p className="font-tall text-[74cqh] leading-none font-extrabold">{next.replace(/\D/g, "")}</p>
            <p className="text-[25cqh] leading-[1.02] font-bold">Who is<br />this?</p>
          </div>
        </Band>
      </div>
    </section>
  );
}
