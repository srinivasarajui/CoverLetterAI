"""CLI entry point for CoverLetterAI workflow testing.

This module provides a command-line interface for testing the cover letter
generation workflow using sample data from a JSON file.
"""

import asyncio
import json
from pathlib import Path
from typing import Tuple

from pydantic import ValidationError

from src.agents.cover_letter import CandidateProfile, JobDetails
from src.agents.workflow import CoverLetterWorkflow
from src.utils.env import validate_env_vars, get_env_api_key

BASE_DIR = Path(__file__).parent
INPUTS_PATH = BASE_DIR / "samples" / "inputs.json"


def load_cover_letter_models(path: Path) -> Tuple[JobDetails, CandidateProfile]:
    """Read the JSON file and hydrate JobDetails/CandidateProfile models."""
    payload = json.loads(path.read_text())
    job_data = payload["job"]
    candidate_data = payload["candidate"]

    job = JobDetails(**job_data)
    candidate = CandidateProfile(**candidate_data)
    return job, candidate

async def main():
    """Run the cover letter generation workflow with sample data.

    Loads job and candidate data from a JSON file, validates the environment,
    and executes the multi-agent workflow to generate a cover letter.
    """
    if not validate_env_vars():
        print("Environment variables not set")
        return

    try:
        job, candidate = load_cover_letter_models(INPUTS_PATH)
    except FileNotFoundError:
        print(f"Input file not found: {INPUTS_PATH}")
        return
    except (json.JSONDecodeError, KeyError, ValidationError) as exc:
        print(f"Failed to parse cover letter inputs: {exc}")
        return

    api_key = get_env_api_key()
    if not api_key:
        print("Failed to get API key from environment")
        return

    workflow = CoverLetterWorkflow(max_iterations=3)

    try:
        result = await workflow.run(job, candidate, api_key)

        print("=== FINAL COVER LETTER ===")
        print(result.cover_letter)

        if result.qa_report.has_issues:
            print("WARNING: QA still flagged outstanding issues after max iterations.")

    except Exception as e:
        print(f"❌ Error: {e}")
        return


if __name__ == "__main__":
    asyncio.run(main())
