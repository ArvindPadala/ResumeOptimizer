import json
from typing import Optional
from gemini_client import GeminiClient, JobDescriptionAnalysis, ResumeAnalysis, GapReport, OptimizedResume

class ResumeOptimizer:
    def __init__(self, api_key: str, model_name: str = 'gemini-1.5-pro'):
        self.client = GeminiClient(api_key, model_name)

    def analyze_job_description(self, jd_text: str) -> JobDescriptionAnalysis:
        prompt = """
        Analyze the following Job Description and extract key information.
        
        CRITICAL INSTRUCTION: Extract every relevant technical skill, tool, framework, language, and soft skill mentioned.
        
        Structure the output as follows:
        - Role Title: The specific job title.
        - Must-Have Keywords: Critical hard skills, technologies, and innovative tools required for the role.
        - Nice-to-Have Keywords: Preferred skills that are not strictly unified but beneficial.
        - Soft Skills: Interpersonal skills, leadership traits, and work style preferences.
        - Domain Keywords: Industry-specific terms (e.g., "FinTech", "SaaS", "Healthcare", "Embedded Systems").
        - Repeated Terms: Terms that appear 3+ times, indicating high importance.
        
        Return the result in JSON format matching the schema.
        """
        return self.client.generate_json(prompt, jd_text, JobDescriptionAnalysis)

    def analyze_resume(self, resume_text: str) -> ResumeAnalysis:
        prompt = """
        Analyze the following Resume and structure the data.
        
        CRITICAL INSTRUCTION: Extract skills not just from the "Skills" section but also infer them from the "Experience" and "Projects" descriptions.
        If a tool or technology is mentioned in a bullet point, it MUST be included in the 'skills_list'.
        
        For each bullet point, identify:
        - role_company: The associated role and company.
        - bullet_text: The original text.
        - tools: Specific tools/technologies mentioned in this bullet.
        - methods: Methodologies or techniques (e.g., Agile, CI/CD).
        - results: Outcomes or impact.
        - metrics_present: True if numbers/quantifiable results are used.
        
        Return the result in JSON format matching the schema.
        """
        return self.client.generate_json(prompt, resume_text, ResumeAnalysis)

    def analyze_gaps(self, jd_analysis: JobDescriptionAnalysis, resume_analysis: ResumeAnalysis) -> GapReport:
        prompt = f"""
        Perform a granular Gap Analysis between the Job Description Profile and the Resume Profile.
        
        Job Description Profile:
        {jd_analysis.model_dump_json()}
        
        Resume Profile:
        {resume_analysis.model_dump_json()}
        
        Task:
        1. Compare the 'Must-Have' and 'Nice-to-Have' keywords from the JD against the Resume.
        2. SMART MATCHING: You MUST account for synonyms and abbreviations.
           - Example: "React" == "React.js" == "ReactJS"
           - Example: "AWS" == "Amazon Web Services"
           - Example: "CI/CD" == "Continuous Integration"
           
        3. Determine Status:
           - 'Matched': The keyword (or its synonym) is clearly present in the resume. 
           - 'Weak': The keyword is mentioned but lacks depth, context, or is in an unrelated section.
           - 'Missing': The keyword is completely absent.
           
        4. For 'Matched' or 'Weak', provide the EXACT evidence snippet from the resume.
        5. Identify the Top 10 most critical missing keywords that would have the highest impact if added.
        
        Return the result in JSON format matching the schema.
        """
        # We pass an empty string as input_text because the data is in the prompt
        return self.client.generate_json(prompt, "Gap Analysis", GapReport)

    def optimize_resume(self, jd_analysis: JobDescriptionAnalysis, resume_analysis: ResumeAnalysis, gap_report: GapReport, truth_notes: str = "") -> OptimizedResume:
        prompt = f"""
        Rewrite the resume to optimize it for the Job Description, strictly adhering to truthfulness and the REQUIRED FORMAT below.
        
        Job Description Profile:
        {jd_analysis.model_dump_json()}
        
        Gap Report:
        {gap_report.model_dump_json()}
        
        Original Resume Sections:
        {resume_analysis.model_dump_json()}
        
        Truth Guardrails (User Notes):
        {truth_notes}
        
        REQUIRED OUTPUT FORMAT (Markdown):
        Your output `markdown_content` MUST follow this exact structure. 
        CRITICAL: 
        1. Use double newlines `\n\n` between sections and paragraphs to ensure they render correctly. 
        2. Do NOT produce a single block of text. 
        3. Use `---` for horizontal lines between major sections if it improves readability (optional).
        4. Lists MUST use `- ` (dash space) for bullets.
        
        ### Structure Template:
        **[Name]**  
        [Role Title]  
        [Phone] | [Email] | [LinkedIn URL] | [GitHub URL]
        
        **Summary**
        
        [A strong professional summary incorporating keywords]
        
        **Core Skills**
        
        **Programming & Querying:** [List]  
        **Data Pipelines & Processing:** [List]  
        **Databases & Warehousing:** [List]  
        **Cloud Platforms:** [List]  
        **Engineering Practices:** [List]  
        **Business Domain:** [List]  
        *(Adjust categories as relevant to the skills, but keep this dense, categorized format)*
        
        **Professional Experience**
        
        **[Company Name]** – [Location if known]  
        [Role Title] | [Start Date] - [End Date]
        
        - [STAR Method Bullet Point 1]
        - [STAR Method Bullet Point 2]
        - [STAR Method Bullet Point 3]
        
        **Education**
        
        **[Degree]** – [Major], [University] | [Location] | [Dates]  
        Coursework: [List relevant courses]
        
        **Projects**
        
        **[Project Name]** | [Tech Stack]: [Description]  
        *(Repeat for projects)*
        
        **Certifications**
        
        [Certification Name] | [Issuer]
        
        **Achievements**
        
        [Award/Achievement] | [Detail]
        
        CRITICAL RULES:
        1. Do NOT invent experiences, titles, or skills not present in the Original Resume or Truth Guardrails.
        2. Incorporate missing keywords ONLY if they are supported by the input data.
        3. If a keyword is important but not supported, add it to 'needs_confirmation'.
        4. Use STAR format for bullets: Action + Context + Tool/Skill + Result.
        5. Quantify outcomes where possible using numbers from the input; do not invent numbers.
        6. STRICTLY follow the formatting (bolding, pipes `|`, spacing).
        7. **ENSURE NEWLINES**: Every section title must be followed by a blank line. Every list item must be on a new line.
        
        Output Requirements:
        - 'markdown_content': The full rewritten resume in Markdown following the format above.
        - 'structured_content': A structured JSON object matching the `StructuredResume` schema. This is CRITICAL for the DOCX template generator. 
          * CRITICAL: Use empty strings `""` for any optional fields (like linkedin, github, location) if the information is not present. Do NOT omit fields.
          * Ensure all fields (contact, experience bullets, etc.) are populated truthfully from the optimized content.
        - 'change_log': A list of what was changed and why.
        - 'needs_confirmation': A list of keywords that could not be added due to lack of evidence.
        """
        return self.client.generate_json(prompt, "Resume Optimization", OptimizedResume)
