import InterviewTable from "../components/interview-table";
import type { InterviewSummary } from "../types/interview";

// Fake data for now. Step 5 replaces it with data from your backend.
const interviews: InterviewSummary[] = [
  { id: 1, company_name: "Acme", status: "Applied", date_of_interview: null },
  { id: 2, company_name: "Globex", status: "Interviewing", date_of_interview: "2027-01-12" },
  { id: 3, company_name: "Initech", status: "Rejected", date_of_interview: "2026-12-04" },
];

export default function HomePage() {
  return (
    <main>
      <h1>Job Tracker</h1>
      <InterviewTable interviews={interviews} />
    </main>
  );
}
