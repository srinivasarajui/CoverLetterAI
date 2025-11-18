import json
from textwrap import dedent
from typing import Optional

from agents import Agent, Runner, OpenAIProvider, RunConfig
from pydantic import BaseModel, Field


class JobDetails(BaseModel):
    """Job posting details for cover letter generation."""

    title: str = Field(..., description="The exact job title listed in the posting")
    company_name: str = Field(..., description="Name of the organization hiring for the role")
    description: str = Field(..., description="Full job description text")
    role_title: Optional[str] = Field(
        default=None, description="Optional alternate label for the role title"
    )
    hiring_manager_name: Optional[str] = Field(
        default=None, description="Hiring manager name if provided in the posting"
    )
    user_guidelines: Optional[str] = Field(
        default=None, description="Any additional formatting or messaging guidance"
    )


class CandidateProfile(BaseModel):
    """Candidate profile information for cover letter generation."""

    name: str = Field(..., description="Candidate's full name")
    email: str = Field(..., description="Candidate's email address")
    phone_number: str = Field(..., description="Candidate's phone number")
    linkedin_url: str = Field(..., description="Candidate's LinkedIn profile URL")
    resume: str = Field(..., description="Candidate's resume or professional summary")


class CoverLetterRequest(BaseModel):
    """Request model combining job and candidate information for prompt generation."""

    job: JobDetails
    candidate: CandidateProfile

    def to_prompt(self) -> str:
        """Convert job and candidate data into a structured prompt for the AI agent.

        Returns:
            Formatted prompt string with JSON payload
        """
        payload = self.model_dump()
        payload_json = json.dumps(payload, indent=2)
        return dedent(
            f"""
            You are provided with a JSON payload that contains two keys: "job" and "candidate".
            Craft a polished cover letter that maps the candidate's experience to the employer's needs.
            Use all contact fields exactly as provided for the signature block and stay under 500 words.

            JSON payload:
            {payload_json}
            """
        ).strip()


def create_writer_agent_instructions() -> str:
    """Create the instructions for the writer agent."""
    return dedent(
        """
        You are a professional writer specializing in formal business correspondence.
        You will always be given a JSON payload describing a job posting and a candidate profile.
        Follow this structure:
        1. Greeting (use provided hiring manager name if included, otherwise "Dear Hiring Manager,")
        2. Opening paragraph expressing interest in the role/company.
        3. One or two body paragraphs that connect key candidate achievements to the job requirements.
        4. Closing paragraph with a confident call to action.
        5. Signature block:
           Sincerely,

           <candidate.name>
           <candidate.email>
           <candidate.phone_number>
           <candidate.linkedin_url>

        Constraints:
        - Never invent facts beyond the candidate resume or job description.
        - Eliminate placeholders; always use the exact strings supplied in the JSON.
        - Keep the letter concise, professional, and under 150 words.
        """
    ).strip()


def create_writer_agent() -> Agent:
    """Create the cover letter writer agent.

    Returns a standard Agent that can be used with any API key via RunConfig.
    """
    return Agent(
        name="Writer",
        instructions=create_writer_agent_instructions(),
        model="gpt-4o-mini",
    )

async def generate_cover_letter_from_models(
    job: JobDetails,
    candidate: CandidateProfile,
    api_key: str,
) -> str:
    """Generate a cover letter when provided with pre-built Pydantic models.

    Args:
        job: Job details
        candidate: Candidate profile
        api_key: OpenAI API key for this request

    Returns:
        Generated cover letter text
    """
    request = CoverLetterRequest(job=job, candidate=candidate)
    writer_agent = create_writer_agent()
    prompt = request.to_prompt()

    # Create provider with user's API key
    provider = OpenAIProvider(api_key=api_key)
    run_config = RunConfig(model_provider=provider)

    # Run agent with user's API key
    result = await Runner.run(writer_agent, prompt, run_config=run_config)
    return result.final_output
