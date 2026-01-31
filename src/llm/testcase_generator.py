from src.llm.prompt_template import test_case_generation_prompt
from src.llm.testcase_schema import test_case_schema

def generate_test_cases(call_llm, ui_context, scenarios):
    # Ensure scenarios is a string for the prompt
    scenarios_text = "\n".join(scenarios) if isinstance(scenarios, list) else scenarios
    
    prompt = test_case_generation_prompt(
        ui_context=ui_context,
        scenarios=scenarios_text,
        schema=test_case_schema()
    )

    messages = [
        {"role": "system", "content": prompt}
    ]

    return call_llm(messages)
