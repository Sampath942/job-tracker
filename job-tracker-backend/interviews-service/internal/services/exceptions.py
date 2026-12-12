class InterviewNotFoundError(Exception):
    """Raised when no interview has the requested id.

    The router turns it into a 404, so the services do not depend on FastAPI.
    """

    def __init__(self, interview_id: int) -> None:
        super().__init__(f"Interview {interview_id} not found")
        self.interview_id = interview_id
