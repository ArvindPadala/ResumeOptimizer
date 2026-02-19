from docx import Document
from docx.shared import Pt
import re
from typing import Dict, List, Any
from gemini_client import StructuredResume

def generate_resume_from_template(template_path: str, data: StructuredResume, output_path: str):
    """
    Generates a resume by filling a DOCX template with structured data.
    """
    doc = Document(template_path)
    
    # 1. Replace Simple Placeholders (Header info)
    replace_placeholder(doc, "{{NAME}}", data.contact_info.name)
    replace_placeholder(doc, "{{ROLE_TITLE}}", data.contact_info.role_title)
    
    # Construct contact line
    contact_parts = [data.contact_info.phone, data.contact_info.email]
    if data.contact_info.linkedin:
        contact_parts.append(data.contact_info.linkedin)
    if data.contact_info.github:
        contact_parts.append(data.contact_info.github)
    contact_line = " | ".join(contact_parts)
    replace_placeholder(doc, "{{CONTACT_INFO}}", contact_line)
    
    replace_placeholder(doc, "{{SUMMARY}}", data.summary)

    # 2. Handle Complex Sections (Skills, Experience, etc.)
    # Strategy: Find the header or placeholder, then insert content after it.
    
    # Skills
    fill_section(doc, "{{SKILLS}}", "Core Skills", format_skills(data.skills))
    
    # Experience
    fill_section(doc, "{{EXPERIENCE}}", "Professional Experience", format_experience(data.experience))
    
    # Projects
    fill_section(doc, "{{PROJECTS}}", "Projects", format_projects(data.projects))
    
    # Education
    fill_section(doc, "{{EDUCATION}}", "Education", format_education(data.education))
    
    # Certifications
    fill_section(doc, "{{CERTIFICATIONS}}", "Certifications", format_certifications(data.certifications))
    
    # Achievements
    fill_section(doc, "{{ACHIEVEMENTS}}", "Achievements", format_achievements(data.achievements))

    doc.save(output_path)
    return output_path

def replace_placeholder(doc, placeholder, text):
    """Replaces a placeholder in the document with text, preserving style."""
    for paragraph in doc.paragraphs:
        if placeholder in paragraph.text:
            # Simple replacement for now. 
            # For strict style preservation in run-level, it's harder, but text assignment usually keeps paragraph style.
            paragraph.text = paragraph.text.replace(placeholder, text)

def fill_section(doc, placeholder, header_text, content_items):
    """
    Locates a section by placeholder OR header text.
    Inserts content items (list of strings or tuples) after it.
    """
    target_para = None
    
    # Try finding placeholder
    for i, p in enumerate(doc.paragraphs):
        if placeholder in p.text:
            target_para = p
            # Clear the placeholder text
            p.text = "" 
            break
    
    # If not found, try finding header
    if not target_para:
        for i, p in enumerate(doc.paragraphs):
            if header_text.lower() in p.text.lower():
                target_para = p
                break
    
    if target_para:
        # Insert content after this paragraph
        # We need to access the parent element to insert xml
        # But python-docx doesn't easily let us insert *after* a paragraph object in the list
        # easy hack: append to end? No, order matters.
        # insert_paragraph_before on the *next* paragraph is the way.
        
        # Find index
        try:
            p_index = doc.paragraphs.index(target_para)
            insert_point = doc.paragraphs[p_index + 1] if p_index + 1 < len(doc.paragraphs) else None
        except ValueError:
            return

        for item in content_items:
            if isinstance(item, str):
                # Simple text paragraph
                if insert_point:
                    new_p = insert_point.insert_paragraph_before(item)
                else:
                    new_p = doc.add_paragraph(item)
            elif isinstance(item, dict):
                # Structured item (e.g. Job)
                # Title line
                if insert_point:
                    p = insert_point.insert_paragraph_before()
                else:
                    p = doc.add_paragraph()
                
                runner = p.add_run(item.get('title', ''))
                runner.bold = True
                
                if item.get('subtitle'):
                    p.add_run(f" | {item['subtitle']}")
                
                # Bullets
                for bullet in item.get('bullets', []):
                    if insert_point:
                        bp = insert_point.insert_paragraph_before(bullet, style='List Paragraph')
                    else:
                        bp = doc.add_paragraph(bullet, style='List Paragraph')

def format_skills(skills_list):
    items = []
    # skills_list is now List[SkillCategory]
    for skill_cat in skills_list:
        category = skill_cat.category_name
        skill_str = ", ".join(skill_cat.skills)
        items.append({"title": f"{category}: ", "subtitle": skill_str})
    return items

def format_experience(experience_list):
    items = []
    for job in experience_list:
        title = f"{job.company}"
        # If location exists
        if job.location:
             title += f" – {job.location}"
             
        subtitle = f"{job.role} | {job.start_date} - {job.end_date}"
        
        items.append({
            "title": title,
            "subtitle": subtitle,
            "bullets": job.bullets
        })
    return items

def format_projects(project_list):
    items = []
    for proj in project_list:
        title = proj.name
        subtitle = f"{proj.tech_stack}: {proj.description}"
        # Handle bullets if they exist (schema has them optional)
        bullets = proj.bullets if hasattr(proj, 'bullets') and proj.bullets else []
        items.append({
            "title": title,
            "subtitle": subtitle,
            "bullets": bullets
        })
    return items

def format_education(edu_list):
    items = []
    for edu in edu_list:
        title = f"{edu.degree}"
        subtitle = f"{edu.university} | {edu.location} | {edu.dates}"
        bullets = []
        if edu.coursework:
            bullets.append(f"Coursework: {edu.coursework}")
        items.append({
            "title": title,
            "subtitle": subtitle,
            "bullets": bullets
        })
    return items

def format_certifications(cert_list):
    items = []
    for cert in cert_list:
        items.append(f"{cert.name} | {cert.issuer}")
    return items

def format_achievements(ach_list):
    items = []
    for ach in ach_list:
        items.append(f"{ach.name} | {ach.detail}")
    return items
