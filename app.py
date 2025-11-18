"""Entry point for Gradio UI application."""

from src.ui.gradio_app import launch_app

def main():
    """Launch the Gradio UI."""

    print("🚀 Launching CoverLetterAI UI...")
    print("📍 Access the app at: http://localhost:7860")
    print("💡 Users will need to enter their own OpenAI API key in the Setup tab")
    print("Press Ctrl+C to stop the server.\n")

    # Launch the app
    launch_app(share=False)


if __name__ == "__main__":
    main()
