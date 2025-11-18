from dataclasses import dataclass
from typing import Optional

from agents import set_tracing_export_api_key, trace

from src.agents.cover_letter import (
    CandidateProfile,
    JobDetails,
    generate_cover_letter_from_models,
)
from src.agents.qa import QualityReport, run_quality_review
from src.agents.rewrite import rewrite_cover_letter


@dataclass
class WorkflowResult:
    """Result of the cover letter generation workflow.

    Attributes:
        cover_letter: Final generated cover letter text
        qa_report: Final quality assessment report
        iterations: Number of QA/rewrite iterations performed
        max_iterations_reached: True if workflow stopped due to iteration limit
    """

    cover_letter: str
    qa_report: QualityReport
    iterations: int
    max_iterations_reached: bool


class CoverLetterWorkflow:
    """Coordinates generation, QA, and rewrites until the draft is approved."""

    def __init__(self, max_iterations: int = 3):
        self.max_iterations = max_iterations

    async def run(
        self, job: JobDetails, candidate: CandidateProfile, api_key: str
    ) -> WorkflowResult:
        """Run the cover letter generation workflow.

        Args:
            job: Job details
            candidate: Candidate profile
            api_key: OpenAI API key to use for all agent calls

        Returns:
            WorkflowResult with final cover letter and QA report
        """
        # Set API key for tracing (no environment variables needed!)
        set_tracing_export_api_key(api_key)

        with trace("Cover Letter Workflow"):
            cover_letter = await generate_cover_letter_from_models(job, candidate, api_key)
            qa_report: Optional[QualityReport] = None
            iterations = 0

            for iterations in range(1, self.max_iterations + 1):
                qa_report = await run_quality_review(cover_letter, job, candidate, api_key)
                if not qa_report.has_issues:
                    break
                cover_letter = await rewrite_cover_letter(
                    cover_letter, qa_report, job, candidate, api_key
                )
            else:
                # Loop exhausted without break; run a final QA pass to capture the latest status.
                qa_report = await run_quality_review(cover_letter, job, candidate, api_key)

        return WorkflowResult(
            cover_letter=cover_letter,
            qa_report=qa_report,
            iterations=iterations,
            max_iterations_reached=qa_report.has_issues,
        )

