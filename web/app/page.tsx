import { Story } from "@/components/story";
import bugs from "@/data/bugs.json";
import report from "@/data/report.json";
import type { Bug, Report } from "@/lib/run";

export default function Home() {
  return <Story savedReport={report as Report} savedBugs={bugs as Bug[]} />;
}
