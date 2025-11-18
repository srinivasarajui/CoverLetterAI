import json
from typing import List, Literal

from agents import Agent, Runner, OpenAIProvider, RunConfig
from pydantic import BaseModel, Field, ValidationError

from src.agents.cover_letter import CandidateProfile, JobDetails


class QualityIssue(BaseModel):
    """Individual quality issue identified in a cover letter during review."""

    code: str = Field(..., description="Machine-friendly identifier of the issue.")
    severity: Literal["low", "medium", "high"] = Field(
        ..., description="Impact level of the issue."
    )
    summary: str = Field(..., description="Short human-readable description of the issue.")
    details: str = Field(
        ..., description="Detailed explanation referencing the cover letter text."
    )
    fix_suggestion: str = Field(
        ..., description="Specific guidance on how to resolve the issue."
    )


class QualityReport(BaseModel):
    """Comprehensive quality assessment report for a cover letter draft."""

    approved: bool = Field(
        ..., description="True only when the cover letter is ready to ship without edits."
    )
    total_issues: int = Field(..., description="Total number of issues identified.")
    issues: List[QualityIssue] = Field(default_factory=list)

    @property
    def has_issues(self) -> bool:
        """Check if the report contains any quality issues.

        Returns:
            True if issues exist, False otherwise
        """
        return bool(self.issues)


def create_qa_agent() -> Agent:
    """Create QA reviewer agent.

    Returns a standard Agent that can be used with any API key via RunConfig.
    """
    return Agent(
        name="QA Reviewer",
        instructions="""
You are a meticulous QA reviewer for executive-level cover letters.

Evaluate the provided draft against the job description, candidate profile, and the following rules:
1. Maximum of 150 words.
2. Must reference the role title and company name exactly as provided.
3. Must clearly connect at least two concrete candidate achievements to job requirements.
4. No placeholders or missing contact information; signature block must list full name, email, phone, and LinkedIn URL exactly as supplied.
5. Tone must be confident, professional, and concise.

Always return a STRICT JSON object with this shape:
{
  "approved": boolean,
  "total_issues": integer,
  "issues": [
    {
      "code": "MISSING_SIGNATURE",
      "severity": "high",
      "summary": "...",
      "details": "...",
      "fix_suggestion": "..."
    }
  ]
}

- Set approved=true only when zero issues remain.
- Severity levels: low, medium, high.
- Include at least one issue whenever requirements are violated or the rationale is weak.
        """.strip(),
        model="gpt-4o-mini",
    )


def _parse_quality_report(raw_output: str) -> QualityReport:
    """Attempt to coerce the agent output into a QualityReport."""
    cleaned = raw_output.strip()
    parse_attempts = [cleaned]

    # Try extracting the first JSON object if extra commentary exists.
    if "{" in cleaned and "}" in cleaned:
        start = cleaned.find("{")
        end = cleaned.rfind("}") + 1
        parse_attempts.append(cleaned[start:end])

    for candidate_text in parse_attempts:
        try:
            return QualityReport.model_validate_json(candidate_text)
        except ValidationError:
            try:
                as_obj = json.loads(candidate_text)
                return QualityReport.model_validate(as_obj)
            except (json.JSONDecodeError, ValidationError):
                continue

    fallback_issue = QualityIssue(
        code="UNPARSABLE_RESPONSE",
        severity="high",
        summary="QA agent response could not be parsed.",
        details=f"Raw output: {raw_output}",
        fix_suggestion="Review QA agent instructions or retry the request.",
    )
    return QualityReport(approved=False, total_issues=1, issues=[fallback_issue])


async def run_quality_review(
    cover_letter: str,
    job: JobDetails,
    candidate: CandidateProfile,
    api_key: str,
) -> QualityReport:
    """Run the QA agent against the latest cover letter draft.

    Args:
        cover_letter: The cover letter to review
        job: Job details
        candidate: Candidate profile
        api_key: OpenAI API key for this request

    Returns:
        QualityReport with issues found
    """
    payload = {
        "job": job.model_dump(),
        "candidate": candidate.model_dump(),
        "cover_letter": cover_letter,
        "instructions": "Return JSON only. Flag every violation, even minor ones.",
    }
    qa_prompt = json.dumps(payload, indent=2)

    qa_agent = create_qa_agent()

    # Create provider with user's API key
    provider = OpenAIProvider(api_key=api_key)
    run_config = RunConfig(model_provider=provider)

    # Run agent with user's API key
    result = await Runner.run(qa_agent, qa_prompt, run_config=run_config)
    return _parse_quality_report(result.final_output)

