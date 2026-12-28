import { sentence, type Twin } from "@/lib/run";

const RULES: [string, string][] = [
  ["all rules", "Every rule at once"], ["age", "Age"], ["sex", "Sex"], ["drug", "The drug"], ["diagnosis", "Diagnosis"], ["result", "Lab result"], ["timing", "Timing"], ["bad input", "Mistakes in the files"],
];

export function TwinList({ twins }: { twins: Twin[] }) {
  const group = (rule: string, counted: boolean) => twins.filter((t) => t.rule === rule && t.should_count === counted);
  return (
    <section className="px-6 py-16 lg:px-12">
      <h2 className="font-sign text-5xl leading-none sm:text-6xl">The same patient, except for one detail</h2>
      <p className="mt-4 max-w-[70ch] text-lg">
        We invented these {twins.length} patients, so we know who must be counted. They hide among the real ones in every run, with new names and IDs each time,
        and they are taken out before the answer is shown. Day one is the first day of the drug.
      </p>
      <table className="mt-8 w-full border-collapse text-left">
        <thead>
          <tr className="border-b-2 border-bottle align-bottom">
            <th scope="col" className="w-1/5 py-2 pr-4 font-normal text-quiet">What we test</th>
            <th scope="col" className="w-2/5 py-2 pr-6">Must be counted</th>
            <th scope="col" className="w-2/5 py-2">Must not be counted</th>
          </tr>
        </thead>
        <tbody>
          {RULES.filter(([rule]) => twins.some((t) => t.rule === rule)).map(([rule, title]) => (
            <tr key={rule} className="border-b border-bottle/25 align-top">
              <th scope="row" className="py-3 pr-4 font-bold">{title}</th>
              {[true, false].map((counted) => (
                <td key={String(counted)} className="py-3 pr-6">
                  <ul className="space-y-1">
                    {group(rule, counted).map((t) => (
                      <li key={t.name} className={t.right ? undefined : "font-bold text-alarm"}>
                        {sentence(t.name)}{!t.right && `: ${t.wrong}`}
                      </li>
                    ))}
                  </ul>
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}
