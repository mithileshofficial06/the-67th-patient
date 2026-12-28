import { type Report, sentence, whole } from "@/lib/run";

/** Every row that went in, and what became of it. */
export function Books({ report }: { report: Report }) {
  const rules = Object.entries({ ...report.changed, ...report.noted }).filter(([, rows]) => rows > 0);
  return (
    <section className="bg-linen px-6 py-16 lg:px-12">
      <h2 className="font-sign text-5xl leading-none sm:text-6xl">No row goes missing</h2>
      <p className="mt-4 max-w-[70ch] text-lg">Every row that went in is either kept or set aside with a reason. If the books do not balance, there is no answer.</p>
      <div className="mt-8 grid gap-x-16 gap-y-10 lg:grid-cols-2">
        <table className="w-full self-start text-left text-sm tabular-nums sm:text-base">
          <thead>
            <tr className="border-b-2 border-bottle">
              <th scope="col" className="py-2">File</th>
              <th scope="col" className="py-2 pl-2 text-right sm:pl-4">Rows in</th>
              <th scope="col" className="py-2 pl-2 text-right sm:pl-4">Kept</th>
              <th scope="col" className="py-2 pl-2 text-right sm:pl-4">Set aside</th>
            </tr>
          </thead>
          <tbody>
            {report.files?.map((book) => (
              <tr key={book.file} className="border-b border-bottle/25 align-top">
                <th scope="row" className="py-3 font-normal">{book.file}</th>
                <td className="py-3 pl-2 text-right sm:pl-4">{whole(book.rows)}</td>
                <td className="py-3 pl-2 text-right sm:pl-4">{whole(book.kept)}</td>
                <td className="py-3 pl-2 text-right sm:pl-4">
                  {Object.entries(book.set_aside).map(([reason, rows]) => <div key={reason}>{whole(rows)} {reason}{rows > 1 && reason.endsWith("row") ? "s" : ""}</div>)}
                  {Object.keys(book.set_aside).length === 0 && "none"}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        <dl className="self-start">
          <div className="border-b-2 border-bottle py-2 font-bold">What changed on the way</div>
          {rules.map(([rule, rows]) => (
            <div key={rule} className="flex justify-between gap-6 border-b border-bottle/25 py-3">
              <dt>{sentence(rule)}</dt>
              <dd className="tabular-nums">{whole(rows)}</dd>
            </div>
          ))}
        </dl>
      </div>
    </section>
  );
}
