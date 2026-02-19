from docx import Document
from docx.shared import Pt, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH

def create_default_template(output_path):
    doc = Document()
    
    # Header
    name_para = doc.add_paragraph("{{NAME}}")
    name_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = name_para.runs[0]
    run.bold = True
    run.font.size = Pt(24)
    
    sub_para = doc.add_paragraph("{{ROLE_TITLE}}")
    sub_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    sub_para.runs[0].font.size = Pt(14)
    
    contact_para = doc.add_paragraph("{{CONTACT_INFO}}")
    contact_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    contact_para.runs[0].font.size = Pt(10)
    
    # Sections
    sections = [
        ("Summary", "{{SUMMARY}}"),
        ("Core Skills", "{{SKILLS}}"),
        ("Professional Experience", "{{EXPERIENCE}}"),
        ("Education", "{{EDUCATION}}"),
        ("Projects", "{{PROJECTS}}"),
        ("Certifications", "{{CERTIFICATIONS}}"),
        ("Achievements", "{{ACHIEVEMENTS}}")
    ]
    
    for title, placeholder in sections:
        doc.add_paragraph() # Spacer
        h = doc.add_paragraph(title)
        h.style = "Heading 1"
        # Add border/shading if possible, or just bold uppercase
        h.runs[0].bold = True
        h.runs[0].font.name = 'Arial'
        
        doc.add_paragraph(placeholder)

    doc.save(output_path)
    print(f"Created default template at {output_path}")

if __name__ == "__main__":
    create_default_template("default_template.docx")
