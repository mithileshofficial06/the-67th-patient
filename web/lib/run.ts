/** What core/pipeline.py writes to report.json and bugs.json, and what core/api.py answers. */

export type Twin = {
  name: string;
  rule: string;
  should_count: boolean;
  was_counted: boolean;
  right: boolean;
  wrong: string;
};

export type FileBook = { file: string; rows: number; kept: number; set_aside: Record<string, number> };

export type Report = {
  question: string;
  status: "released" | "refused" | "withheld";
  answer: number | null;
  twins: Twin[];
  problems: string[];
  files?: FileBook[];
  changed?: Record<string, number>;
  noted?: Record<string, number>;
  leaks?: number;
  seconds: number;
  finished: string;
};

export type Bug = {
  key: string;
  what: string;
  same_number: boolean;
  caught: boolean;
  problems: string[];
  number_in_public: number | null;
};

export type Choices = {
  diagnoses: { code: string; name: string | null; patients: number }[];
  drugs: { drug: string; patients: number }[];
  labs: { code: string; name: string | null; unit: string | null; patients: number }[];
};

export type Answer = { status: "counted" | "refused" | "withheld"; patients: number | null; twins?: number; reason?: string };

/** The questions behind "examples" are written like in the address of the query API. */
export type SavedAnswers = { choices: Choices; examples: Record<string, Answer> };

/** A problem reads "name of the twin: what went wrong". A few are about the whole run and have no twin. */
export function readProblem(problem: string, twins: Twin[]) {
  const twin = twins.find((t) => problem.startsWith(`${t.name}: `));
  if (!twin) {
    const sum = problem.match(/^(\d+) twins should raise the count by \1, but it rose by (\d+)$/);
    return { twin: null, wrong: sum ? `${sum[1]} of them must be counted, but the program counted ${sum[2]}` : problem, kind: "count" as const };
  }
  const wrong = problem.slice(twin.name.length + 2);
  const kind = wrong.startsWith("must not be counted") ? "intruder" : wrong.startsWith("must be counted") ? "missing" : "mislaid";
  const rows = wrong.match(/^must set aside (\d+) rows? as '(.+?)', but set aside (nothing|\d+)/);
  const plain = kind === "mislaid" && rows ? `${rows[1]} of its rows are marked “${rows[2]}” in a right run, but here ${rows[3] === "nothing" ? "none" : `only ${rows[3]}`}` : wrong.split("; ")[0];
  return { twin: twin.name, wrong: plain, kind: kind as "intruder" | "missing" | "mislaid" };
}

/** 67 -> "67th" */
export function place(n: number) {
  const ending = n % 100 > 10 && n % 100 < 14 ? "th" : (["th", "st", "nd", "rd"][n % 10] ?? "th");
  return `${n}${ending}`;
}

export const sentence = (text: string) => text.charAt(0).toUpperCase() + text.slice(1);
export const whole = (n: number) => n.toLocaleString("en-US");
