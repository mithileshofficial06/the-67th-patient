/** What core/pipeline.py writes to report.json and bugs.json. */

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

/** A problem reads "name of the twin: what went wrong". A few are about the whole run and have no twin. */
export function readProblem(problem: string, twins: Twin[]) {
  const twin = twins.find((t) => problem.startsWith(`${t.name}: `));
  if (!twin) return { twin: null, wrong: problem, kind: "count" as const };
  const wrong = problem.slice(twin.name.length + 2);
  const kind = wrong.startsWith("must not be counted") ? "intruder" : wrong.startsWith("must be counted") ? "missing" : "mislaid";
  return { twin: twin.name, wrong: wrong.split("; ")[0], kind: kind as "intruder" | "missing" | "mislaid" };
}

/** 67 -> "67th" */
export function place(n: number) {
  const ending = n % 100 > 10 && n % 100 < 14 ? "th" : (["th", "st", "nd", "rd"][n % 10] ?? "th");
  return `${n}${ending}`;
}

export const sentence = (text: string) => text.charAt(0).toUpperCase() + text.slice(1);
export const whole = (n: number) => n.toLocaleString("en-US");
