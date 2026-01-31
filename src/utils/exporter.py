import pandas as pd
import io
import re

def export_to_excel(test_cases_text):
    """
    Parses the LLM-generated test cases and converts them into an Excel buffer.
    """
    
    # Split by common test case headers
    sections = re.split(r'###\s*Test Case|Test Case\s*(?:ID)?\s*[:#]', test_cases_text, flags=re.I)
    data = []
    
    for section in sections:
        if not section.strip() or len(section.strip()) < 20: continue
        
        tc = {}
        
        def safe_search(patterns, text, flags=re.S):
            for pattern in patterns:
                match = re.search(pattern, text, flags)
                if match and match.groups():
                    return match.group(1).strip()
                elif match:
                    return match.group(0).strip()
            return "N/A"

        # ID Extraction
        tc['ID'] = safe_search([r'ID:\s*(.*)', r'^\s*(TC-\d+)'], section, flags=re.M)
        if tc['ID'] == "N/A": tc['ID'] = section.split('\n')[0].strip()[:10]

        # Title Extraction
        tc['Title'] = safe_search([r'Title:\s*(.*)', r'ID:.*?\n\s*(.*)'], section)
        
        # Preconditions Extraction
        tc['Preconditions'] = safe_search([r'Preconditions:\s*(.*?)(?=\n-|\n[A-Z]|$)', r'Pre-conditions:\s*(.*)'], section)
        
        # Steps Extraction
        tc['Steps'] = safe_search([r'Steps:\s*(.*?)(?=\n-|\n[A-Z]|$)', r'Test Steps:\s*(.*)'], section)
        
        # Expected Result
        tc['Expected Result'] = safe_search([r'Expected Result:\s*(.*)', r'Expected:\s*(.*)'], section)
        
        # Scenario mapping
        tc['Scenario'] = safe_search([r'Scenario Mapping:\s*(.*)', r'Scenario:\s*(.*)'], section)
        
        data.append(tc)

    if not data:
        # Fallback for completely unstructured text
        data = [{"ID": "TC-1", "Title": "Generated Test Suite", "Preconditions": "N/A", "Steps": test_cases_text[:500], "Expected Result": "See text", "Scenario": "N/A"}]

    df = pd.DataFrame(data)
    
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, sheet_name='Test Cases')
    
    return output.getvalue()
