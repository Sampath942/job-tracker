import type { InterviewSummary } from "@/types/interview";

export default function InterviewTable({ interviews }: { interviews: InterviewSummary[] }) {
  return (
    <table>
      <thead>
        <tr>
          <th>Company</th>
          <th>Status</th>
          <th>Interview date</th>
        </tr>
      </thead>
      <tbody>
        {interviews.map((interview) => (
          <tr key={interview.id}>
            <td>{interview.company_name}</td>
            <td>{interview.status}</td>
            <td className="font-mono">{interview.date_of_interview ?? "Not scheduled"}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
