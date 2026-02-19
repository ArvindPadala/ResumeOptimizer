import os
import json
import hashlib
from typing import List, Optional, Any, Dict
from pathlib import Path
import google.generativeai as genai
from pydantic import BaseModel, Field

# Ensure cache directory exists
CACHE_DIR = Path(".cache")
CACHE_DIR.mkdir(exist_ok=True)

class JobDescriptionAnalysis(BaseModel):
    role_title: Optional[str] = Field(description="The job title extracted from the description")
    must_have_keywords: List[str] = Field(description="List of critical skills and requirements")
    nice_to_have_keywords: List[str] = Field(description="List of preferred but not critical skills")
    soft_skills: List[str] = Field(description="List of interpersonal or behavioral skills")
    domain_keywords: List[str] = Field(description="Keywords specific to the industry or domain")
    repeated_terms: List[str] = Field(description="Terms that appear frequently in the job description")

class ResumeBullet(BaseModel):
    role_company: str = Field(description="Role and Company associated with this bullet")
    bullet_text: str = Field(description="The text content of the bullet point")
    tools: List[str] = Field(description="Tools mentioned in the bullet")
    methods: List[str] = Field(description="Methods or techniques mentioned")
    results: List[str] = Field(description="Outcomes or results achieved")
    metrics_present: bool = Field(description="Whether the bullet point contains metrics/quantification")

class ResumeSection(BaseModel):
    section_name: str = Field(description="Name of the resume section (e.g., Experience, Education)")
    content: str = Field(description="Raw text content of the section")

class ResumeAnalysis(BaseModel):
    sections: List[ResumeSection] = Field(description="Extracted sections of the resume")
    skills_list: List[str] = Field(description="Extracted skills from the resume")
    bullets: List[ResumeBullet] = Field(description="Detailed analysis of bullet points")

class GapReportItem(BaseModel):
    keyword: str = Field(description="The keyword being analyzed")
    importance: str = Field(description="'Must have' or 'Nice to have'")
    status: str = Field(description="'Matched', 'Missing', or 'Weak'")
    evidence: Optional[str] = Field(description="Snippet from resume supporting the match, or explanation of weakness")

class GapReport(BaseModel):
    items: List[GapReportItem] = Field(description="List of gap analysis items")
    top_missing_keywords: List[str] = Field(description="Top 10 most critical missing keywords")

class ContactInfo(BaseModel):
    name: str
    role_title: str
    phone: str
    email: str
    linkedin: str = Field(description="LinkedIn URL, or empty string if not present")
    github: str = Field(description="GitHub URL, or empty string if not present")

class WorkExperience(BaseModel):
    company: str
    location: str = Field(description="Location, or empty string")
    role: str
    start_date: str
    end_date: str
    bullets: List[str]

class EducationItem(BaseModel):
    degree: str
    university: str
    location: str = Field(description="Location, or empty string")
    dates: str
    coursework: str = Field(description="Relevant coursework, or empty string")

class ProjectItem(BaseModel):
    name: str
    tech_stack: str = Field(description="Tech stack used, or empty string")
    description: str
    bullets: List[str] = Field(description="List of bullet points about the project")

class CertificationItem(BaseModel):
    name: str
    issuer: str

class AchievementItem(BaseModel):
    name: str
    detail: str

class SkillCategory(BaseModel):
    category_name: str
    skills: List[str]

class StructuredResume(BaseModel):
    contact_info: ContactInfo
    summary: str
    skills: List[SkillCategory] = Field(description="List of skill categories")
    experience: List[WorkExperience]
    education: List[EducationItem]
    projects: List[ProjectItem]
    certifications: List[CertificationItem]
    achievements: List[AchievementItem]

class OptimizedResume(BaseModel):
    markdown_content: str = Field(description="Full text of the optimized resume in Markdown format")
    structured_content: StructuredResume = Field(description="Structured data for DOCX template generation")
    change_log: List[str] = Field(description="List of changes made and why")
    needs_confirmation: List[str] = Field(description="Keywords that could not be truthfully added without user input")

class GeminiClient:
    def __init__(self, api_key: str, model_name: str = 'gemini-1.5-pro'):
        if not api_key:
            raise ValueError("API Key is required")
        genai.configure(api_key=api_key)
        self.model = genai.GenerativeModel(model_name)

    @staticmethod
    def list_available_models(api_key: str) -> List[str]:
        if not api_key:
            return []
        try:
            genai.configure(api_key=api_key)
            models = []
            for m in genai.list_models():
                if 'generateContent' in m.supported_generation_methods:
                    models.append(m.name)
            return sorted(models)
        except Exception:
            return []

    def _get_cache_key(self, prompt: str, input_hash: str) -> str:
        combined = f"{prompt}{input_hash}".encode('utf-8')
        return hashlib.sha256(combined).hexdigest()

    def _get_cached_response(self, cache_key: str) -> Optional[Dict]:
        cache_file = CACHE_DIR / f"{cache_key}.json"
        if cache_file.exists():
            try:
                with open(cache_file, 'r') as f:
                    return json.load(f)
            except Exception:
                return None
        return None

    def _save_to_cache(self, cache_key: str, data: Dict):
        cache_file = CACHE_DIR / f"{cache_key}.json"
        with open(cache_file, 'w') as f:
            json.dump(data, f)

    def generate_json(self, prompt: str, input_text: str, schema: Any) -> Any:
        input_hash = hashlib.sha256(input_text.encode('utf-8')).hexdigest()
        cache_key = self._get_cache_key(prompt, input_hash)
        
        cached = self._get_cached_response(cache_key)
        if cached:
            try:
                # Validate cached data against schema
                return schema(**cached)
            except Exception:
                pass # If validation fails, regenerate

        try:
            full_prompt = f"{prompt}\n\nInput:\n{input_text}"
            
            # Using generation_config for JSON mode
            generation_config = genai.GenerationConfig(
                response_mime_type="application/json",
                response_schema=schema
            )
            
            response = self.model.generate_content(
                full_prompt,
                generation_config=generation_config
            )
            
            result_json = json.loads(response.text)
            
            # Save raw json to cache
            self._save_to_cache(cache_key, result_json)
            
            # Return parsed object
            return schema(**result_json)
            
        except Exception as e:
            # Simple retry logic could go here, or just raise
            print(f"Error generating content: {e}")
            raise e
