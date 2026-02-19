from docx import Document
from docx.shared import Pt
import re
from io import BytesIO

def create_docx_from_markdown(markdown_text: str, output_path: str):
    """
    Converts a Markdown string (simple format) to a DOCX file.
    Handles headers (#, ##) and bullet points (-).
    """
    doc = Document()
    
    # Simple styling
    style = doc.styles['Normal']
    font = style.font
    font.name = 'Calibri'
    font.size = Pt(11)

    for line in markdown_text.split('\n'):
        line = line.strip()
        if not line:
            continue
            
        if line.startswith('# '):
            doc.add_heading(line[2:], level=1)
        elif line.startswith('## '):
            doc.add_heading(line[2:], level=2)
        elif line.startswith('### '):
            doc.add_heading(line[3:], level=3)
        elif line.startswith('- ') or line.startswith('* '):
            p = doc.add_paragraph(line[2:], style='List Bullet')
        else:
            doc.add_paragraph(line)
            
    doc.save(output_path)
    return output_path

def create_docx_with_preservation(original_docx_stream, markdown_text: str, output_path: str):
    """
    Attempts to preserve formatting of the original DOCX by identifying sections and replacing text.
    Fallback to simple markdown conversion if original is not a valid DOCX or structure is too complex.
    """
    print("Starting DOCX preservation...")
    if not original_docx_stream:
        print("No original stream, falling back.")
        return create_docx_from_markdown(markdown_text, output_path)

    try:
        # Reset stream and load document
        original_docx_stream.seek(0)
        doc = Document(original_docx_stream)
        
        # 1. Parse Markdown into conceptual sections
        sections = {}
        current_section = None
        
        lines = markdown_text.split('\n')
        buffer = []
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            # Check for header
            is_header_line = line.startswith('#')
            if is_header_line:
                # Save previous section
                if current_section:
                    sections[current_section] = list(buffer)
                
                # Start new section
                header_text = line.lstrip('#').strip().lower()
                current_section = header_text
                buffer = []
            else:
                buffer.append(line)
        
        # Save last section
        if current_section:
            sections[current_section] = list(buffer)
            
        print(f"Markdown sections found: {list(sections.keys())}")

        # 2. Map start indices of matchable headers in DOCX
        docx_headers = []
        
        normalized_section_keys = {k.lower(): k for k in sections.keys()}
        
        for i, p in enumerate(doc.paragraphs):
            text = p.text.strip().lower()
            if not text:
                continue
            
            # Clean text for matching (remove colons etc)
            clean_text = text.replace(':', '').strip()
            
            # Check if this paragraph matches a known section header
            matched_key = None
            if clean_text in normalized_section_keys:
                matched_key = normalized_section_keys[clean_text]
            elif any(k in clean_text for k in normalized_section_keys):
                # Weaker match: "Professional Experience" matches "Experience"
                for k in normalized_section_keys:
                    # Check if the text is largely just the key
                    if k in clean_text and len(clean_text) < 50: 
                        matched_key = normalized_section_keys[k]
                        break
            
            if matched_key:
                print(f"Matched DOCX header '{text}' to section '{matched_key}'")
                docx_headers.append({
                    'index': i,
                    'key': matched_key,
                    'paragraph': p
                })

        if not docx_headers:
            print("No matching headers found in DOCX. Falling back to simple generation.")
            return create_docx_from_markdown(markdown_text, output_path)

        # 3. Replace content
        replacement_plan = [] # List of (header_paragraph, next_header_paragraph_or_none, content_lines)
        
        for i, header_info in enumerate(docx_headers):
            key = header_info['key']
            start_p = header_info['paragraph']
            
            # Determine end of this section (start of next header)
            end_p = None
            if i + 1 < len(docx_headers):
                end_p = docx_headers[i+1]['paragraph']
            
            replacement_plan.append({
                'start_p': start_p,
                'end_p': end_p,
                'content': sections[key]
            })

        # Now execute replacements
        def delete_paragraph(paragraph):
            p = paragraph._element
            p.getparent().remove(p)
            p._p = p._element = None

        all_paragraphs = doc.paragraphs
        
        for plan in replacement_plan:
            start_p = plan['start_p']
            end_p = plan['end_p']
            new_lines = plan['content']
            
            # Collect paragraphs to delete
            to_delete = []
            started = False
            finished = False
            
            for p in doc.paragraphs:
                if p == start_p:
                    started = True
                    continue
                if p == end_p:
                    finished = True
                    break
                if started:
                    to_delete.append(p)
            
            # Delete old content
            for p in to_delete:
                delete_paragraph(p)
                
            # Insert new content
            # If end_p exists, insert before it. 
            # If end_p is None, we need to append to the end.
            # BUT python-docx doesn't easily let us "append to end" if we are iterating? 
            # Actually doc.add_paragraph appends to end.
            
            if end_p:
                print(f"Inserting {len(new_lines)} lines before next header.")
                for line in new_lines:
                    # Clean line markdown bullets
                    if line.startswith('- ') or line.startswith('* '):
                        clean_line = line[2:]
                        style = 'List Bullet'
                    else:
                        clean_line = line
                        style = 'Normal'
                    
                    try:
                        end_p.insert_paragraph_before(clean_line, style=style)
                    except Exception:
                        end_p.insert_paragraph_before(clean_line)
            else:
                print(f"Appending {len(new_lines)} lines to end of doc.")
                for line in new_lines:
                     if line.startswith('- ') or line.startswith('* '):
                        doc.add_paragraph(line[2:], style='List Bullet')
                     else:
                        doc.add_paragraph(line)

        doc.save(output_path)
        print("Preservation successful.")
        return output_path

    except Exception as e:
        print(f"Preservation failed with error: {e}")
        return create_docx_from_markdown(markdown_text, output_path)
