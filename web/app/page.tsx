import { Story } from "@/components/story";
import answers from "@/data/answers.json";
import bugs from "@/data/bugs.json";
import report from "@/data/report.json";
import type { Bug, Report, SavedAnswers } from "@/lib/run";

export default function Home() {
  return <Story savedReport={report as Report} savedBugs={bugs as Bug[]} savedAnswers={answers as SavedAnswers} />;
}
