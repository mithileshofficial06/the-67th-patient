import { type Report, sentence, whole } from "@/lib/run";
import { Dish } from "./dish";
import { Patch } from "./sewn";
import { Stitched } from "./stitched";

/** Every row that went in, and what became of it. */
export function Count({ report }: { report: Report }) {
  const rules = Object.entries({ ...report.changed, ...report.noted }).filter(([, rows]) => rows > 0);
  const files = report.files ?? [];
  const aside = files.flatMap((file) => Object.entries(file.set_aside).map(([reason, rows]) => ({ reason, rows, file: file.file })));
  const total = aside.reduce((sum, { rows }) => sum + rows, 0);
  return (
    <section id="count" className="px-5 py-24 sm:px-10 lg:px-[4vw]">
      <Stitched text="Nothing gets lost" className="text-[clamp(3rem,7vw,7.5rem)] leading-none" />
      <p className="mt-5 max-w-[64ch] text-xl leading-snug text-mint lg:text-[1.45rem]">
        Before surgeons close a wound, they count their tools again. We do the same with the rows of the files: each one is either kept,
        or set aside with a reason. If the count does not add up, there is no answer.
      </p>
      <div className="mt-10 grid items-center gap-x-[4vw] gap-y-10 lg:grid-cols-[minmax(0,60fr)_minmax(0,36fr)]">
        <Patch className="px-5 py-6 sm:px-9">
          <table className="w-full text-left text-[0.84rem] tabular-nums sm:text-xl">
            <thead>
              <tr className="font-tall text-base font-extrabold sm:text-2xl">
                <th scope="col" className="pb-1">File</th>
                {["Rows in", "Kept", "Set aside"].map((title) => <th key={title} scope="col" className="pb-1 pl-2 text-right sm:pl-3">{title}</th>)}
              </tr>
            </thead>
            <tbody>
              {files.map((file) => (
                <tr key={file.file} className="border-t border-drape/25">
                  <th scope="row" className="py-2.5 font-normal">{file.file}</th>
                  <td className="py-2.5 pl-2 text-right sm:pl-3">{whole(file.rows)}</td>
                  <td className="py-2.5 pl-2 text-right sm:pl-3">{whole(file.kept)}</td>
                  <td className={`py-2.5 pl-2 text-right sm:pl-3 ${file.rows > file.kept ? "font-bold text-rose" : ""}`}>{whole(file.rows - file.kept)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </Patch>
        <Dish number={whole(total)} words={aside.length === 1 ? `${aside[0].reason}${total === 1 ? "" : "s"}` : "rows set aside"} className="mx-auto max-w-[36rem]" />
      </div>
      {aside.length > 1 && (
        <ul className="mt-8 columns-1 gap-10 text-lg sm:columns-2 lg:columns-3">
          {aside.map(({ reason, rows, file }) => <li key={file + reason}><b>{whole(rows)}</b> in {file}: {reason}</li>)}
        </ul>
      )}
      <h3 className="mt-12 font-tall text-3xl font-extrabold">What was changed on the way, in rows</h3>
      <dl className="mt-3 gap-x-[4vw] lg:columns-2">
        {rules.map(([rule, rows]) => (
          <div key={rule} className="flex break-inside-avoid justify-between gap-6 border-t border-cotton/30 py-2.5 text-lg">
            <dt className="text-mint">{sentence(rule)}</dt>
            <dd className="font-bold tabular-nums">{whole(rows)}</dd>
          </div>
        ))}
      </dl>
    </section>
  );
}
