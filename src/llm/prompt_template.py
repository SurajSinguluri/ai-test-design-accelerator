def scenario_prompt(ui_context: dict, module_name: str) -> str:
    return f"""
You are a QA engineer.

Application UI context:
{ui_context}

Task:
Generate ONLY test scenarios for the module: "{module_name}"

Rules:
- Do NOT generate test cases
- Do NOT include steps
- Do NOT include test data
- Each scenario must be clear and high-level
- Cover:
  - Positive scenarios
  - Negative scenarios
  - Edge cases

Output format:
- Numbered list of test scenarios
"""

def test_case_generation_prompt(ui_context, scenarios, schema):
    return f"""
You are a Senior QA Engineer.

Application UI Exploration Context:
{ui_context}

Approved Test Scenarios:
{scenarios}

Your task:
Generate detailed test cases for each approved scenario.

Rules:
- One scenario may produce multiple test cases
- Include positive, negative, and edge cases
- Do not invent UI elements
- Use ONLY elements from UI context
- Follow the schema strictly

{schema}
"""
