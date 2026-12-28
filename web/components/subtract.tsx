/** The written explanation from the brief, with made-up numbers. */
export function Subtract() {
  return (
    <section className="px-6 py-16 lg:px-12">
      <h2 className="font-sign text-5xl leading-none sm:text-6xl">Two safe answers can still give one person away</h2>
      <div className="mt-8 grid gap-10 lg:grid-cols-2">
        <dl className="self-start text-lg">
          {[
            ["Diabetes, and an HbA1c above 8.9", "41"],
            ["Diabetes, and an HbA1c above 9.0", "40"],
          ].map(([question, count]) => (
            <div key={question} className="flex items-baseline justify-between gap-6 border-b border-bottle/25 py-3">
              <dt>{question}</dt>
              <dd className="font-sign text-6xl leading-none">{count}</dd>
            </div>
          ))}
          <div className="flex items-baseline justify-between gap-6 py-3 font-bold text-alarm">
            <dt>Exactly one patient has 9.0</dt>
            <dd className="font-sign text-6xl leading-none font-normal">1</dd>
          </div>
        </dl>
        <div className="max-w-[62ch] space-y-4 text-lg">
          <p>Both questions are allowed, because both groups are large. Subtract them, and one person is left. The numbers here are made up, but we tried it on our own API and it works.</p>
          <p>
            Refusing small counts protects single answers. It does not protect a series of them. A real hospital should also remember what each researcher has asked, refuse a question whose
            group differs from an earlier one by fewer than 10 people, and round its counts. This version does none of that.
          </p>
        </div>
      </div>
    </section>
  );
}
