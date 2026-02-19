# ATS Resume Optimizer

A Streamlit-based web application that optimizes resumes for Applicant Tracking Systems (ATS) using the Gemini API.

## Features
- **Keyword Gap Analysis**: Identifies missing critical keywords from the Job Description.
- **Resume Optimization**: Rewrites the resume to include missing keywords truthfully.
- **Truth Guardrails**: Ensures no hallucinations by using only provided evidence.
- **Side-by-Side Comparison**: View original vs. optimized resume with a change log.
- **Export**: Download the optimized resume as DOCX and the gap report as JSON.

## Prerequisites
- Python 3.8+
- Gemini API Key

## Setup & Installation

1.  **Clone the repository** (if applicable) or navigate to the project directory.

2.  **Create a virtual environment**:
    ```bash
    python -m venv .venv
    source .venv/bin/activate  # On Windows: .venv\Scripts\activate
    ```

3.  **Install dependencies**:
    ```bash
    pip install -r requirements.txt
    ```

4.  **Set up Environment Variables**:
    Create a `.env` file in the root directory (optional, or enter in UI):
    ```
    GEMINI_API_KEY=your_api_key_here
    ```

## Running the Application

1.  **Start Streamlit**:
    ```bash
    streamlit run app.py
    ```

2.  **Open in Browser**:
    The app will open automatically at `http://localhost:8501`.

## Usage

1.  **Inputs**:
    - Enter your Gemini API Key (if not in `.env`).
    - Paste or Upload a Job Description (PDF, DOCX, TXT).
    - Paste or Upload your Resume (PDF, DOCX, TXT).
    - (Optional) Add "Truth Guardrails" notes to support adding missing skills.

2.  **Analyze**:
    - Click "Analyze & Optimize".

3.  **Review Results**:
    - **Keyword Gaps**: See what you're missing.
    - **Optimized Resume**: View and download the improved version.
    - **Side-by-Side**: Compare changes.
    - **Needs Confirmation**: See keywords that couldn't be added truthfully.

## Project Structure

- `app.py`: Main Streamlit application.
- `gemini_client.py`: Handles Gemini API interactions and caching.
- `resume_optimizer.py`: Core optimization logic.
- `file_parser.py`: Text extraction from files.
- `utils.py`: Helper functions (DOCX export).
- `samples/`: Sample JD and Resume for testing.
