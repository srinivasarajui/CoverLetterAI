"""Gradio UI for CoverLetterAI - Tabbed layout with readable sizing."""

import asyncio
import json
from datetime import datetime
from pathlib import Path
from typing import List, Tuple, Dict

import gradio as gr

from src.agents.cover_letter import CandidateProfile, JobDetails
from src.agents.workflow import CoverLetterWorkflow
from src.utils.env import validate_openai_key

# Directory for storing profiles
PROFILES_DIR = Path(__file__).parent.parent.parent / "profiles"
PROFILES_DIR.mkdir(exist_ok=True)


def load_profile_names() -> List[str]:
    """Get list of saved profile names."""
    if not PROFILES_DIR.exists():
        return []
    profiles = [f.stem for f in PROFILES_DIR.glob("*.json")]
    return sorted(profiles) if profiles else []


def save_candidate_profile(profile_name: str, name: str, email: str, phone: str, linkedin: str, resume: str) -> Tuple[str, gr.Dropdown]:
    """Save candidate profile to file."""
    if not profile_name:
        return "❌ Enter a profile name", gr.Dropdown()

    if not all([name, email, phone, linkedin, resume]):
        return "❌ Fill all fields first", gr.Dropdown()

    profile_data = {
        "name": name,
        "email": email,
        "phone": phone,
        "linkedin": linkedin,
        "resume": resume,
    }

    profile_file = PROFILES_DIR / f"{profile_name}.json"
    profile_file.write_text(json.dumps(profile_data, indent=2))

    return f"✅ Saved '{profile_name}'", gr.Dropdown(choices=load_profile_names(), value=profile_name)


def load_candidate_profile(profile_name: str) -> Tuple[str, str, str, str, str, str]:
    """Load candidate profile from file."""
    if not profile_name:
        return "❌ Select a profile", "", "", "", "", ""

    profile_file = PROFILES_DIR / f"{profile_name}.json"
    if not profile_file.exists():
        return "❌ Profile not found", "", "", "", "", ""

    try:
        data = json.loads(profile_file.read_text())
        return (
            f"✅ Loaded '{profile_name}'",
            data.get("name", ""),
            data.get("email", ""),
            data.get("phone", ""),
            data.get("linkedin", ""),
            data.get("resume", ""),
        )
    except Exception as e:
        return f"❌ Error: {e}", "", "", "", "", ""


def delete_candidate_profile(profile_name: str) -> Tuple[str, gr.Dropdown]:
    """Delete candidate profile."""
    if not profile_name:
        return "❌ Select a profile to delete", gr.Dropdown()

    profile_file = PROFILES_DIR / f"{profile_name}.json"
    if profile_file.exists():
        profile_file.unlink()
        return f"✅ Deleted '{profile_name}'", gr.Dropdown(choices=load_profile_names(), value=None)

    return "❌ Profile not found", gr.Dropdown()


def validate_api_key(api_key: str) -> str:
    """Validate OpenAI API key."""
    if not api_key:
        return "❌ Please enter an API key"

    is_valid, message = validate_openai_key(api_key)
    return message


async def generate_cover_letter_async(
    api_key: str,
    job_title: str,
    company_name: str,
    job_description: str,
    hiring_manager_name: str,
    role_title: str,
    user_guidelines: str,
    candidate_name: str,
    candidate_email: str,
    candidate_phone: str,
    candidate_linkedin: str,
    candidate_resume: str,
    history: List[Dict],
    progress=gr.Progress()
) -> Tuple[str, str, List[Dict], str]:
    """Generate cover letter and update history."""

    if not api_key:
        return "", "❌ Please enter your OpenAI API key in the Setup tab", history, ""

    try:
        progress(0.1, desc="Validating inputs...")

        if not all([job_title, company_name, job_description, candidate_name,
                   candidate_email, candidate_phone, candidate_linkedin, candidate_resume]):
            return "", "❌ Fill all required fields (marked with *)", history, ""

        progress(0.2, desc="Building models...")
        job = JobDetails(
            title=job_title,
            company_name=company_name,
            description=job_description,
            role_title=role_title or None,
            hiring_manager_name=hiring_manager_name or None,
            user_guidelines=user_guidelines or None,
        )

        candidate = CandidateProfile(
            name=candidate_name,
            email=candidate_email,
            phone_number=candidate_phone,
            linkedin_url=candidate_linkedin,
            resume=candidate_resume,
        )

        progress(0.3, desc="Running AI workflow...")

        # Run workflow with user's API key (passed directly to agents)
        workflow = CoverLetterWorkflow(max_iterations=3)
        result = await workflow.run(job, candidate, api_key)

        progress(0.95, desc="Complete!")

        status_lines = [
            "✅ **Cover Letter Generated Successfully!**",
            "",
            f"**Workflow Stats:**",
            f"- Iterations: {result.iterations}",
            f"- QA Issues: {result.qa_report.total_issues}",
        ]

        if result.qa_report.has_issues:
            status_lines.append("\n⚠️ **QA Feedback:**")
            for issue in result.qa_report.issues[:3]:
                status_lines.append(f"- [{issue.severity}] {issue.summary}")

        status_message = "\n".join(status_lines)

        if history is None:
            history = []

        history.append({
            "timestamp": datetime.now().strftime("%H:%M:%S"),
            "job_title": job_title,
            "company": company_name,
            "letter": result.cover_letter,
        })

        history_md = "\n\n".join([
            f"**{i+1}. {h['job_title']}** @ {h['company']} ({h['timestamp']})"
            for i, h in enumerate(reversed(history[-5:]))
        ]) if history else "*No generation history yet*"

        return result.cover_letter, status_message, history, history_md

    except Exception as e:
        return "", f"❌ **Error:** {str(e)}", history, ""


def generate_cover_letter(*args, **kwargs):
    """Synchronous wrapper for the async cover letter generation function.

    This allows the async workflow to be called from Gradio's synchronous event handlers.
    """
    return asyncio.run(generate_cover_letter_async(*args, **kwargs))


def clear_job_form():
    """Clear job fields."""
    return "", "", "", "", "", ""


def create_ui() -> gr.Blocks:
    """Create tabbed UI with readable sizing."""

    with gr.Blocks(
        title="CoverLetterAI",
        theme=gr.themes.Soft(),
        css="""
        .api-section { background: #f0f7ff; padding: 16px; border-radius: 8px; margin-bottom: 16px; }
        """
    ) as app:

        gr.Markdown("# 📝 CoverLetterAI")
        gr.Markdown("Generate professional cover letters powered by AI with built-in quality assurance.")

        history_state = gr.State([])

        # Tabbed Interface
        with gr.Tabs() as tabs:
            # Tab 1: Setup
            with gr.Tab("⚙️ Setup"):
                # API Key Section
                with gr.Group(elem_classes=["api-section"]):
                    gr.Markdown("### 🔑 API Key (Required)")
                    gr.Markdown("Enter your OpenAI API key to use the app. Get one at [platform.openai.com](https://platform.openai.com/api-keys)")

                    with gr.Row():
                        api_key_input = gr.Textbox(
                            label="OpenAI API Key *",
                            type="password",
                            placeholder="sk-proj-...",
                            scale=3,
                        )
                        validate_btn = gr.Button("✓ Validate Key", scale=1, variant="secondary")

                    api_status = gr.Markdown("")
                    gr.Markdown("*Your API key is only stored in your browser session and never saved to disk.*")

                gr.Markdown("---")
                gr.Markdown("### Save Your Profile")
                gr.Markdown("Enter your information once and reuse it for multiple cover letters.")

                # Profile Management
                gr.Markdown("**Load Saved Profile**")
                with gr.Row():
                    profile_dropdown = gr.Dropdown(
                        choices=load_profile_names(),
                        label="Saved Profiles",
                        scale=2,
                    )
                    profile_load_btn = gr.Button("📂 Load", scale=1)
                    profile_delete_btn = gr.Button("🗑️ Delete", scale=1)

                profile_status = gr.Markdown("")

                gr.Markdown("---")
                gr.Markdown("### Your Information")

                with gr.Row():
                    candidate_name = gr.Textbox(
                        label="Full Name *",
                        placeholder="e.g., John Smith",
                        scale=1,
                    )
                    candidate_email = gr.Textbox(
                        label="Email *",
                        placeholder="e.g., john@example.com",
                        scale=1,
                    )

                with gr.Row():
                    candidate_phone = gr.Textbox(
                        label="Phone Number *",
                        placeholder="e.g., +1 555-123-4567",
                        scale=1,
                    )
                    candidate_linkedin = gr.Textbox(
                        label="LinkedIn URL *",
                        placeholder="e.g., https://linkedin.com/in/johnsmith",
                        scale=1,
                    )

                candidate_resume = gr.TextArea(
                    label="Resume / Professional Summary *",
                    placeholder="Paste your resume or professional summary here...",
                    lines=15,
                )

                gr.Markdown("**Save Profile for Later Use**")
                with gr.Row():
                    profile_name_input = gr.Textbox(
                        label="Profile Name",
                        placeholder="e.g., My Profile",
                        scale=2,
                    )
                    profile_save_btn = gr.Button("💾 Save Profile", scale=1, variant="primary")

            # Tab 2: Generate
            with gr.Tab("🚀 Generate"):
                gr.Markdown("### Enter Job Information")

                with gr.Row():
                    job_title = gr.Textbox(
                        label="Job Title *",
                        placeholder="e.g., Senior Software Engineer",
                        scale=1,
                    )
                    company_name = gr.Textbox(
                        label="Company Name *",
                        placeholder="e.g., Tech Corp",
                        scale=1,
                    )

                job_description = gr.TextArea(
                    label="Job Description *",
                    placeholder="Paste the full job description here...",
                    lines=12,
                )

                with gr.Row():
                    hiring_manager_name = gr.Textbox(
                        label="Hiring Manager Name (Optional)",
                        placeholder="e.g., Jane Doe",
                        scale=1,
                    )
                    role_title = gr.Textbox(
                        label="Alternative Role Title (Optional)",
                        placeholder="If different from job title",
                        scale=1,
                    )

                user_guidelines = gr.TextArea(
                    label="Additional Guidelines (Optional)",
                    placeholder="Any specific formatting or messaging guidance...",
                    lines=3,
                )

                with gr.Row():
                    generate_btn = gr.Button(
                        "🚀 Generate Cover Letter",
                        variant="primary",
                        size="lg",
                        scale=2,
                    )
                    clear_btn = gr.Button(
                        "🔄 Clear Job Form",
                        size="lg",
                        scale=1,
                    )

                gr.Markdown("---")
                gr.Markdown("### 📄 Generated Cover Letter")

                output_letter = gr.TextArea(
                    label="",
                    placeholder="Your generated cover letter will appear here...",
                    lines=20,
                    show_copy_button=True,
                )

                status_output = gr.Markdown("*Click 'Generate Cover Letter' to start*")

                with gr.Accordion("📚 Generation History", open=False):
                    history_display = gr.Markdown("*No generation history yet*")

        # Event Handlers

        # API key validation
        validate_btn.click(
            fn=validate_api_key,
            inputs=[api_key_input],
            outputs=[api_status],
        )

        # Profile management
        profile_save_btn.click(
            fn=save_candidate_profile,
            inputs=[profile_name_input, candidate_name, candidate_email, candidate_phone, candidate_linkedin, candidate_resume],
            outputs=[profile_status, profile_dropdown],
        )

        profile_load_btn.click(
            fn=load_candidate_profile,
            inputs=[profile_dropdown],
            outputs=[profile_status, candidate_name, candidate_email, candidate_phone, candidate_linkedin, candidate_resume],
        )

        profile_delete_btn.click(
            fn=delete_candidate_profile,
            inputs=[profile_dropdown],
            outputs=[profile_status, profile_dropdown],
        )

        # Generate cover letter
        generate_btn.click(
            fn=generate_cover_letter,
            inputs=[
                api_key_input,
                job_title, company_name, job_description,
                hiring_manager_name, role_title, user_guidelines,
                candidate_name, candidate_email, candidate_phone,
                candidate_linkedin, candidate_resume,
                history_state,
            ],
            outputs=[output_letter, status_output, history_state, history_display],
        )

        # Clear job form
        clear_btn.click(
            fn=clear_job_form,
            outputs=[job_title, company_name, job_description, hiring_manager_name, role_title, user_guidelines],
        )

    return app


def launch_app(share: bool = False):
    """Launch the Gradio app."""
    app = create_ui()
    app.launch(
        share=share,
        server_name="0.0.0.0",
        server_port=7860,
    )
