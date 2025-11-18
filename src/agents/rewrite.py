import json

from agents import Agent, Runner, OpenAIProvider, RunConfig

from src.agents.cover_letter import CandidateProfile, JobDetails
from src.agents.qa import QualityReport


def create_rewrite_agent() -> Agent:
    """Create revision writer agent.

    Returns a standard Agent that can be used with any API key via RunConfig.
    """
    return Agent(
        name="Revision Writer",
        instructions="""
You are a senior editor who specializes in executive cover letters.

You will receive:
1. The current cover letter draft.
2. A structured QA report describing every issue.
3. Job and candidate context.

Your job:
- Fix every listed issue precisely.
- Preserve accurate facts from the candidate resume and job description.
- Keep the letter under 150 words with a confident, professional tone.
- Maintain the signature block using the exact candidate contact information.
- Return ONLY the revised cover letter text, no explanations.
        """.strip(),
        model="gpt-4o-mini",
    )


async def rewrite_cover_letter(
    cover_letter: str,
    report: QualityReport,
    job: JobDetails,
    candidate: CandidateProfile,
    api_key: str,
) -> str:
    """Rewrite the cover letter using the QA findings as guidance.

    Args:
        cover_letter: Current cover letter draft
        report: QA report with issues
        job: Job details
        candidate: Candidate profile
        api_key: OpenAI API key for this request

    Returns:
        Revised cover letter text
    """
    payload = {
        "job": job.model_dump(),
        "candidate": candidate.model_dump(),
        "current_cover_letter": cover_letter,
        "quality_report": report.model_dump(),
        "instructions": "Address every issue and keep the improved cover letter under 150 words.",
    }
    prompt = json.dumps(payload, indent=2)

    rewrite_agent = create_rewrite_agent()

    # Create provider with user's API key
    provider = OpenAIProvider(api_key=api_key)
    run_config = RunConfig(model_provider=provider)

    # Run agent with user's API key
    result = await Runner.run(rewrite_agent, prompt, run_config=run_config)
    return result.final_output.strip()

