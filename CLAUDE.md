# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

CoverLetterAI is an AI-powered cover letter generation system built using the OpenAI Agents SDK. It implements an iterative workflow where specialized agents collaborate to draft, review, and refine cover letters based on job descriptions and candidate profiles.

## Development Setup

This project uses `uv` as the package manager.

### Command-Line Interface

Run the CLI version for batch processing:

```bash
uv run main.py
```

This reads input from `samples/inputs.json` and outputs the cover letter to stdout.

### Web UI

Launch the Gradio web interface:

```bash
uv run app.py
```

Then open your browser to http://localhost:7860

**UI Features:**
- Tabbed interface (Setup → Generate)
- BYOK (Bring Your Own Key) - users provide their own OpenAI API key
- Profile management - save and reuse candidate information
- Real-time progress tracking through the workflow
- Visual display of QA feedback and iteration count
- Copy-to-clipboard functionality for generated letters
- No authentication required - completely public-friendly

## Environment Configuration

### For Development (CLI)

The CLI (`main.py`) requires an `OPENAI_API_KEY` environment variable:

```bash
# Optional - only for CLI development
OPENAI_API_KEY=your_key_here
```

### For Web UI (BYOK Mode)

The web UI does NOT require a server API key. Users provide their own keys via the UI:

1. User enters their OpenAI API key in the Setup tab
2. Key is stored in browser session only (never saved to disk)
3. Key is used for their cover letter generation
4. Safe for public deployment with zero API costs

**No authentication needed** - users manage their own API keys and costs

## Architecture

### Multi-Agent Workflow Pattern

The application implements an **iterative quality assurance workflow** with three specialized agents:

1. **Writer Agent** (`src/agents/cover_letter.py`) - Generates initial cover letter drafts from structured input (JobDetails + CandidateProfile). Uses GPT-4o-mini with strict formatting constraints (150 words max, specific signature block structure).

2. **QA Reviewer Agent** (`src/agents/qa.py`) - Evaluates drafts against quality rules and returns structured JSON reports (QualityReport with severity-ranked issues). Always returns structured feedback, never just approves.

3. **Revision Writer Agent** (`src/agents/rewrite.py`) - Takes the current draft + QA report and produces an improved version addressing all flagged issues.

### Workflow Orchestration

The `CoverLetterWorkflow` class (`src/agents/workflow.py:22`) coordinates the iterative loop:
- Generates initial draft → QA review → rewrite (if issues found)
- Repeats up to `max_iterations` (default: 3)
- Tracks whether max iterations were reached vs. QA approval
- Uses OpenAI Agents SDK's `trace()` context for observability

### Data Flow

Input: `samples/inputs.json` contains job posting and candidate profile as JSON
↓
Parsed into Pydantic models: `JobDetails` and `CandidateProfile` (main.py:16)
↓
Fed into `CoverLetterWorkflow.run()`
↓
Output: Final cover letter text + QA report + iteration metadata

### Key Design Patterns

- **Structured Output with Pydantic**: All agent inputs/outputs use validated Pydantic models
- **Graceful Degradation**: QA parser (`qa.py:71`) falls back to a structured error report if agent output is unparsable
- **Async-First**: All agent interactions are `async` using `Runner.run()`
- **Separation of Concerns**: Each agent has single-purpose instructions; workflow logic is isolated in the workflow class

## Guardrails Integration

All agents are wrapped with OpenAI Guardrails using `GuardrailAgent` for safety and content moderation:

### Pipeline Configurations

Located in `guardrail_configs/pipeline_config.py`:

1. **COVER_LETTER_PIPELINE_CONFIG** - Used by Writer and Rewrite agents
   - **Pre-flight guardrails**: Content moderation (hate, violence, self-harm) and PII detection (SSN, credit cards)
   - **Input guardrails**: Custom prompt check to validate professional cover letter standards
   - **Output guardrails**: Content moderation on generated text

2. **QA_PIPELINE_CONFIG** - Used by QA Reviewer agent
   - **Pre-flight guardrails**: Basic content moderation (hate, violence)
   - **Input guardrails**: Validates that input is a proper cover letter draft

### Exception Handling

The workflow handles two types of guardrail exceptions:

- `InputGuardrailTripwireTriggered` - Raised when input violates guardrails (main.py:52)
- `OutputGuardrailTripwireTriggered` - Raised when agent output violates guardrails (main.py:58)

Both exceptions are caught at the workflow level and provide detailed information about which guardrail was triggered.

### Customizing Guardrails

To modify guardrail behavior:
1. Edit configurations in `guardrail_configs/pipeline_config.py`
2. Available guardrail types: Moderation, Contains PII, Custom Prompt Check, URL Filter
3. Adjust confidence thresholds, categories, or add new guardrail stages (pre_flight, input, output)

## Web UI Architecture

The Gradio-based web UI (`src/ui/gradio_app.py`) provides a user-friendly interface:

**Components:**
- **Form input tab**: Manual entry of job and candidate details
- **JSON upload tab**: Bulk upload using JSON files (matches `samples/inputs.json` format)
- **Real-time progress**: Uses Gradio's `progress` parameter to show workflow stages
- **Error handling**: Displays guardrail violations with detailed feedback
- **Output display**: Shows generated letter with QA stats and copy button

**Entry Point:**
- `app.py` - Launches the Gradio server on port 7860
- No authentication required (BYOK mode)
- Users validate their own API keys in the UI

**Deployment:**
- See `DEPLOYMENT.md` for detailed cloud deployment instructions
- Tested on HuggingFace Spaces (free tier)
- `requirements.txt` included for standard Python deployments

## Security Architecture

### API Key Isolation (Multi-User Safety)

The app implements **async-safe API key isolation** to prevent cross-user contamination in concurrent scenarios:

**Problem:** Multiple users generating cover letters simultaneously could interfere with each other's API keys if using global state (environment variables).

**Solution:** Context-local storage using Python's `contextvars` module:

```python
# src/utils/env.py
from contextvars import ContextVar

_user_api_key: ContextVar[Optional[str]] = ContextVar('user_api_key', default=None)

@contextmanager
def temp_api_key(api_key: str):
    """Set user-specific API key in context-local storage (async-safe)."""
    token = _user_api_key.set(api_key)
    try:
        yield
    finally:
        _user_api_key.reset(token)

def get_user_api_key() -> Optional[str]:
    """Get the current user's API key from context-local storage."""
    return _user_api_key.get()
```

**How It Works:**
1. Each user's request runs in its own async context
2. `contextvars` provides isolated storage per async context (like thread-local, but for async)
3. Agent factory functions (`create_writer_agent()`, `create_qa_agent()`, `create_rewrite_agent()`) retrieve the user's API key from context
4. Even if 100 users generate cover letters simultaneously, each sees only their own API key

**Testing:**
- Run `test_concurrent_users.py` to verify isolation
- Simulates concurrent users with different API keys
- Verifies no key leakage between sessions

**Benefits:**
- ✅ No billing cross-contamination between users
- ✅ Thread-safe and async-safe
- ✅ Works with Gradio's concurrent request handling
- ✅ Users can only be charged for their own usage

### API Key Storage

**User API Keys:**
- Stored only in browser session (Gradio session state)
- Never persisted to disk or logs
- Cleared when browser session ends
- Users re-enter their key each session

**Best Practices:**
- No server-side API key storage
- Each user pays for their own usage
- Zero API costs for the application host
- Suitable for public deployment without authentication

## Key Dependencies

- `openai-agents>=0.5.1` - OpenAI Agents SDK for building multi-agent workflows
- `openai-guardrails>=0.1.0` - OpenAI Guardrails for content safety and validation
- `gradio>=5.0.0` - Web UI framework (pure Python, no JavaScript required)
- `pydantic>=2.12.4` - Data validation and structured models (JobDetails, CandidateProfile, QualityReport)
- `dotenv>=0.9.9` - Environment variable management
- Python 3.13+ required
