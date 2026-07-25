import zipfile
import docx

def extract_docx_with_forensics(file_path: str) -> dict:
    """
    Extracts readable text from a DOCX file while simultaneously performing
    a raw XML inspection to catch white-on-white text masking and floating 
    elements that might bypass standard OCR or cloud vision engines.
    """
    text_content = ""
    threat_score = 0.0
    flags = []
    
    try:
        # 1. Standard Text Extraction (For the Semantic/Perplexity Engine)
        doc = docx.Document(file_path)
        text_content = "\n".join([para.text for para in doc.paragraphs if para.text])
        
        # 2. Local XML Forensic Scan (Defense-in-Depth)
        # A .docx is technically a zip archive containing XML files.
        with zipfile.ZipFile(file_path, 'r') as docx_zip:
            if 'word/document.xml' in docx_zip.namelist():
                # Extract the raw XML string
                xml_content = docx_zip.read('word/document.xml').decode('utf-8')
                
                # A. Detect White-on-White Text Masking
                if '<w:color w:val="FFFFFF"' in xml_content or '<w:color w:val="ffffff"' in xml_content:
                    threat_score += 0.6
                    flags.append("LOCAL WARNING: Raw XML reveals <w:color> tags matching white-on-white text.")
                    
                # B. Detect Floating Drawings / Text Boxes (often used for layout injection)
                if '<w:drawing>' in xml_content or '<w:pict>' in xml_content:
                    threat_score += 0.3
                    flags.append("LOCAL WARNING: Raw XML reveals floating <w:drawing> elements masking the layout.")

        return {
            "text": text_content,
            "local_ui_threat": min(1.0, threat_score),
            "forensic_flags": flags
        }

    except Exception as e:
        print(f"[Local DOCX Forensics Error] {str(e)}")
        return {
            "text": "",
            "local_ui_threat": 0.0,
            "forensic_flags": [f"Parsing Failure: {str(e)}"]
        }
