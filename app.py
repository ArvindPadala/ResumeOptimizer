import streamlit as st
import os
import json
from dotenv import load_dotenv
from file_parser import parse_file
from resume_optimizer import ResumeOptimizer
from utils import create_docx_from_markdown
from gemini_client import GeminiClient

# Load environment variables
load_dotenv()

st.set_page_config(page_title="ATS Resume Optimizer", layout="wide")

def main():
    st.title("ATS Resume Optimizer")
    
    # Initialize session state
    if "analysis_results" not in st.session_state:
        st.session_state.analysis_results = None
    if "available_models" not in st.session_state:
        st.session_state.available_models = []

    # sidebar
    with st.sidebar:
        st.header("Inputs")
        
        env_api_key = os.getenv("GEMINI_API_KEY", "")
        api_key = st.text_input("Enter GEMINI_API_KEY", value=env_api_key, type="password")
        
        if not api_key:
            st.warning("Please set GEMINI_API_KEY environment variable or enter it here.")
            return

        # Model Selection
        # User requested specific models
        MODEL_MAPPING = {
            "Gemini 3 Flash": "models/gemini-3-flash-preview",
            "Gemini 2.5 Flash Lite": "models/gemini-2.5-flash-lite",
            "Gemini 2.5 Flash TTS": "models/gemini-2.5-flash-preview-tts",
            "Gemini 2.5 Flash": "models/gemini-2.5-flash"
        }
        
        selected_model_name = st.selectbox(
            "Select Gemini Model",
            options=list(MODEL_MAPPING.keys()),
            index=0,
            help="Select the Gemini model version to use."
        )
        
        selected_model = MODEL_MAPPING[selected_model_name]

        # Template Selection
        st.subheader("Resume Template")
        template_file = st.file_uploader("Upload DOCX Template (Optional)", type=["docx"])
        
        if template_file:
            with open("custom_template.docx", "wb") as f:
                f.write(template_file.getbuffer())
            current_template = "custom_template.docx"
            st.success("Custom template loaded!")
        else:
            current_template = "default_template.docx"
            if not os.path.exists(current_template):
                 # Create default if missing
                 from create_template import create_default_template
                 create_default_template(current_template)

        st.subheader("Truth Guardrails")
        truth_notes = st.text_area("Add notes/facts not in resume (e.g. recent projects)", height=150)
        jd_input_method = st.radio("Input Method", ["Paste Text", "Upload File"], key="jd_method")
        jd_text = ""
        if jd_input_method == "Paste Text":
            jd_text = st.text_area("Paste Job Description", height=200)
        else:
            jd_file = st.file_uploader("Upload Job Description", type=["pdf", "docx", "txt"])
            if jd_file:
                jd_text = parse_file(jd_file)

        st.subheader("Resume")
        resume_input_method = st.radio("Input Method", ["Paste Text", "Upload File"], key="resume_method")
        resume_text = ""
        if resume_input_method == "Paste Text":
            resume_text = st.text_area("Paste Resume", height=200)
        else:
            resume_file = st.file_uploader("Upload Resume", type=["pdf", "docx", "txt"])
            if resume_file:
                resume_text = parse_file(resume_file)

        st.subheader("Optional")
        truth_notes = st.text_area("Truth Guardrails (Notes)", height=100, help="Facts to support adding missing keywords (e.g., 'Used Python for 3 years at Company X').")
        
        analyze_btn = st.button("Step 1: Analyze Gaps", type="primary")

    if analyze_btn:
        if not jd_text or not resume_text:
            st.error("Please provide both Job Description and Resume.")
            return
            
        with st.spinner("Initializing Gemini Client..."):
            try:
                optimizer = ResumeOptimizer(api_key, model_name=selected_model)
            except Exception as e:
                st.error(f"Failed to initialize Gemini Client: {e}")
                return

        # Step 1: Analyze JD
        with st.spinner("Analyzing Job Description..."):
            try:
                jd_analysis = optimizer.analyze_job_description(jd_text)
            except Exception as e:
                st.error(f"Error analyzing Job Description: {e}")
                return

        # Step 2: Analyze Resume
        with st.spinner("Analyzing Resume..."):
            try:
                resume_analysis = optimizer.analyze_resume(resume_text)
            except Exception as e:
                st.error(f"Error analyzing Resume: {e}")
                return

        # Step 3: Gap Analysis
        with st.spinner("Performing Gap Analysis..."):
            try:
                gap_report = optimizer.analyze_gaps(jd_analysis, resume_analysis)
            except Exception as e:
                st.error(f"Error performing Gap Analysis: {e}")
                return

        # Store intermediate results
        st.session_state.analysis_results = {
            "jd_analysis": jd_analysis,
            "resume_analysis": resume_analysis,
            "gap_report": gap_report,
            "resume_text": resume_text,
            "resume_file": resume_file if resume_input_method == "Upload File" else None,
            "optimized_resume": None # Not yet generated
        }
        
    # Check if we have analysis results to show
    if st.session_state.analysis_results:
        results = st.session_state.analysis_results
        gap_report = results["gap_report"]
        
        st.divider()
        st.header("Step 2: Review & Optimize")
        
        col_review, col_action = st.columns([2, 1])
        
        with col_review:
            # Display Missing Keywords for selection
            missing_keywords = [item.keyword for item in gap_report.items if item.status in ["Missing", "Weak"]]
            
            # Default to selecting all top missing keywords? Or just let user pick?
            # Let's pre-select top missing ones
            default_selection = [k for k in missing_keywords if k in gap_report.top_missing_keywords]
            
            selected_keywords = st.multiselect(
                "Select Missing Keywords to Add (Truthfully)",
                options=missing_keywords,
                default=default_selection,
                help="Select the keywords you want the AI to try and incorporate into your resume. It will only add them if it can find truth/context for them."
            )
        
        with col_action:
            st.info("Click below to generate the resume with selected keywords.")
            optimize_btn = st.button("Generate Optimized Resume", type="primary")

        if optimize_btn:
            with st.spinner("Optimizing Resume..."):
                try:
                    # Initialize optimizer again (stateless mostly)
                    optimizer = ResumeOptimizer(api_key, model_name=selected_model)
                    
                    # Filter Gap Report
                    # We want to keep ONLY:
                    # 1. Matched items (to maintain context)
                    # 2. Selected Missing/Weak items (to establish targets)
                    # We discard unselected Missing/Weak items so the AI ignores them
                    
                    filtered_items = []
                    for item in gap_report.items:
                        if item.status == "Matched":
                            filtered_items.append(item)
                        elif item.keyword in selected_keywords:
                            filtered_items.append(item)
                    
                    # Create a new filtered gap report object
                    # We need to import GapReport class to instantiate it properly if we were strictly typing,
                    # but Pydantic models can be copied.
                    # Simple way: modify the existing object's copy
                    filtered_gap_report = gap_report.model_copy(deep=True)
                    filtered_gap_report.items = filtered_items
                    # Update top missing to only reflect selected ones
                    filtered_gap_report.top_missing_keywords = [k for k in gap_report.top_missing_keywords if k in selected_keywords]

                    optimized_resume = optimizer.optimize_resume(
                        results["jd_analysis"], 
                        results["resume_analysis"], 
                        filtered_gap_report, 
                        truth_notes
                    )
                    
                    # Save optimized resume
                    st.session_state.analysis_results["optimized_resume"] = optimized_resume
                    st.success("Optimization Complete! See tabs below.")
                    
                except Exception as e:
                    st.error(f"Error optimizing Resume: {e}")

        # Display Results if available (Optimized Resume)
        if st.session_state.analysis_results.get("optimized_resume"):
            results = st.session_state.analysis_results
            optimized_resume = results["optimized_resume"]
            
            # Create tabs
            tab1, tab2, tab3, tab4 = st.tabs(["Keyword Gaps", "Optimized Resume", "Side-by-Side", "Needs Confirmation"])

            # --- Tab 1: Keyword Gaps ---
            with tab1:
                st.subheader("Keyword Gap Analysis")
                # Show the ORIGINAL gap report here so they see what was missing initially
                orig_gap_report = results["gap_report"]
                
                # Top Missing Keywords
                if orig_gap_report.top_missing_keywords:
                    st.error(f"**Top Missing Keywords:** {', '.join(orig_gap_report.top_missing_keywords)}")
                
                # Table
                gap_data = []
                for item in orig_gap_report.items:
                    gap_data.append({
                        "Keyword": item.keyword,
                        "Importance": item.importance,
                        "Status": item.status,
                        "Evidence": item.evidence
                    })
                st.table(gap_data)
                
                # Download Gap Report
                st.download_button(
                    "Download Gap Report (JSON)",
                    data=orig_gap_report.model_dump_json(indent=2),
                    file_name="gap_report.json",
                    mime="application/json"
                )

            # --- Tab 2: Optimized Resume ---
            with tab2:
                st.subheader("Optimized Resume")
                st.markdown(optimized_resume.markdown_content)
                
                # Generate DOCX
                docx_path = "optimized_resume.docx"
                
                
                # Check for structured content for template generation
                if hasattr(optimized_resume, 'structured_content') and optimized_resume.structured_content:
                    from docx_generator import generate_resume_from_template
                    try:
                        # Use the template selected in sidebar
                        template_path = "default_template.docx"
                        if 'current_template' in locals():
                            template_path = current_template
                            
                        # Ensure template exists
                        if not os.path.exists(template_path):
                             from create_template import create_default_template
                             create_default_template("default_template.docx")
                             template_path = "default_template.docx"

                        generate_resume_from_template(template_path, optimized_resume.structured_content, docx_path)
                        st.success(f"Generated using template: {template_path}")
                    except Exception as e:
                        st.error(f"Error with template generation: {e}")
                        create_docx_from_markdown(optimized_resume.markdown_content, docx_path)
                
                else:
                    # Fallback Logic
                    original_file = results.get("resume_file")
                    is_docx = False
                    if original_file and hasattr(original_file, 'name') and original_file.name.lower().endswith('.docx'):
                        is_docx = True
                    
                    if is_docx:
                        try:
                            # Save temp file for preservation utils
                            with open("temp_orig.docx", "wb") as f:
                                f.write(original_file.getbuffer())
                            from utils import create_docx_with_preservation
                            create_docx_with_preservation("temp_orig.docx", optimized_resume.markdown_content, docx_path)
                        except Exception as e:
                             st.warning(f"Preservation failed, using standard generation: {e}")
                             create_docx_from_markdown(optimized_resume.markdown_content, docx_path)
                    else:
                        create_docx_from_markdown(optimized_resume.markdown_content, docx_path)
                
                with open(docx_path, "rb") as f:
                    st.download_button(
                        "Download Optimized Resume (DOCX)",
                        data=f,
                        file_name="optimized_resume.docx",
                        mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document"
                    )

            # --- Tab 3: Side-by-Side ---
            with tab3:
                col1, col2 = st.columns(2)
                with col1:
                    st.subheader("Original Resume")
                    st.text(results["resume_text"])
                with col2:
                    st.subheader("Optimized Resume")
                    st.markdown(optimized_resume.markdown_content)
                
                st.divider()
                st.subheader("Change Log")
                for change in optimized_resume.change_log:
                    st.markdown(f"- {change}")

            # --- Tab 4: Needs Confirmation ---
            with tab4:
                st.subheader("Items Needing Confirmation")
                st.info("These keywords were found in the JD but could not be added because they lacked evidence in your resume or notes.")
                for item in optimized_resume.needs_confirmation:
                    st.warning(f"- {item}")


if __name__ == "__main__":
    main()
