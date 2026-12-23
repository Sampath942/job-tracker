type Interview = {
  id: number;
  company_name: string;
  status: string;
  date_of_interview: string | null;
};

export default function InterviewTable({ interviews }: { interviews: Interview[] }) {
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
            <td>{interview.date_of_interview ?? "Not scheduled"}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
