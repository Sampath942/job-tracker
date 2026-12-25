import InterviewTable from "@/components/interview-table";
import { Button } from "@/components/ui/button";
import type { InterviewSummary } from "@/types/interview";

// Fake data for now. Step 10 replaces it with data from your backend.
const interviews: InterviewSummary[] = [
  { id: 1, company_name: "Acme", status: "Applied", date_of_interview: null },
  { id: 2, company_name: "Globex", status: "Interviewing", date_of_interview: "2027-01-12" },
  { id: 3, company_name: "Initech", status: "Rejected", date_of_interview: "2026-12-04" },
];

export default function HomePage() {
  return (
    <main className="mx-auto max-w-6xl px-6 py-8">
      <h1 className="mb-6 text-2xl font-bold">Job Tracker</h1>
      <Button className="mb-6 rounded-full">Add Application</Button>
      <InterviewTable interviews={interviews} />
    </main>
  );
}
