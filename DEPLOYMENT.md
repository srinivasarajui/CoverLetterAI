# Deployment Guide

This guide covers deploying the CoverLetterAI web UI to various platforms.

## Quick Start (Local)

1. **Install dependencies:**
   ```bash
   uv sync
   ```

2. **Launch the UI:**
   ```bash
   uv run app.py
   ```

3. **Access the application:**
   - Open your browser to http://localhost:7860
   - Enter your OpenAI API key in the Setup tab
   - Start generating cover letters!

## Deploy to HuggingFace Spaces (Free Cloud Hosting)

HuggingFace Spaces offers free hosting for Gradio applications.

### Steps:

1. **Create a HuggingFace account:**
   - Go to https://huggingface.co/join
   - Sign up for a free account

2. **Create a new Space:**
   - Go to https://huggingface.co/new-space
   - Choose a name (e.g., `coverletterai`)
   - Select **Gradio** as the Space SDK
   - Choose **Public** or **Private** visibility
   - Click "Create Space"

3. **No secrets needed!**

   - The app uses BYOK (Bring Your Own Key) mode
   - Users will enter their own OpenAI API keys via the UI
   - No configuration required - just deploy!

4. **Upload your code:**

   **Option A: Using Git**
   ```bash
   # Add HuggingFace remote
   git remote add hf https://huggingface.co/spaces/srinivasarajui/cover_letter_ai
   https://huggingface.co/spaces/<your-username>/<space-name>

   # Push to HuggingFace
   git push hf main
   ```

   **Option B: Using the Web UI**
   - Click "Files" → "Add file" → "Upload files"
   - Upload all project files (or create a `.zip` and upload)

5. **Your Space will automatically build and deploy!**
   - Access it at: `https://huggingface.co/spaces/<your-username>/<space-name>`

### Important Files for HuggingFace Spaces:

- `app.py` - Entry point (must be in root directory)
- `requirements.txt` - Python dependencies
- `.env` - Not uploaded (use Spaces secrets instead)

## Deploy to Other Platforms

### Render.com

1. Create a new **Web Service**
2. Connect your GitHub repository
3. Set build command: `pip install -r requirements.txt`
4. Set start command: `python app.py`
5. Add environment variables in dashboard
6. Deploy!

### Railway.app

1. Create a new project from GitHub repo
2. Railway auto-detects Python and uses `requirements.txt`
3. Add environment variables in settings
4. Set start command: `python app.py` (if not auto-detected)
5. Deploy!

### Google Cloud Run

1. Create a `Dockerfile`:
   ```dockerfile
   FROM python:3.13-slim
   WORKDIR /app
   COPY requirements.txt .
   RUN pip install -r requirements.txt
   COPY . .
   EXPOSE 7860
   CMD ["python", "app.py"]
   ```

2. Build and deploy:
   ```bash
   gcloud builds submit --tag gcr.io/PROJECT-ID/coverletterai
   gcloud run deploy --image gcr.io/PROJECT-ID/coverletterai --platform managed
   ```

## BYOK (Bring Your Own Key) Mode

The app is designed for public deployment:

- **No server API key needed** - users provide their own
- **No authentication needed** - users manage their own costs
- **Zero API costs for you** - users pay for their own usage
- **Completely public-friendly** - safe to deploy anywhere

Each user enters their OpenAI API key in the Setup tab, and it's stored only in their browser session.

## Production Considerations

1. **User API Key Security:**
   - Keys stored in browser session only
   - Never logged or saved to disk
   - Users responsible for their own key security

2. **Scaling:**
   - Gradio handles concurrent requests well
   - For high traffic, consider scaling horizontally
   - Monitor OpenAI API usage and costs

3. **Monitoring:**
   - Set up logging for errors
   - Monitor guardrail triggers
   - Track API usage and costs

4. **Cost Management:**
   - Each cover letter generation uses multiple API calls (Writer → QA → Rewrite)
   - Default is 3 iterations max per letter
   - Adjust `max_iterations` in `CoverLetterWorkflow` to control costs

## Troubleshooting

### "Please enter your OpenAI API key in the Setup tab"
- Users need to enter their own API key in the UI
- No server-side API key configuration needed

### "Module not found" errors
- Ensure `requirements.txt` is up to date: `uv pip compile pyproject.toml -o requirements.txt`
- Check that all dependencies are installed

### Port issues
- Default port is 7860
- Change in `app.py` if needed: `launch_app(..., server_port=YOUR_PORT)`

## Support

For issues or questions:
- Check the [CLAUDE.md](CLAUDE.md) for architecture details
- Review logs for error messages
- Test locally first before deploying
