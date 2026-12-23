// The only status words the backend accepts (see StatusEnum in the backend).
export type InterviewStatus = "Applied" | "Interviewing" | "Selected" | "Rejected";

// One row of the interview list, matching InterviewSummaryRead in the backend.
export interface InterviewSummary {
  id: number;
  company_name: string;
  status: InterviewStatus;
  date_of_interview: string | null; // "YYYY-MM-DD", or null if not scheduled
}
