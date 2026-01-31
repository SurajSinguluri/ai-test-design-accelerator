import json
from src.llm.prompt_template import scenario_prompt

def generate_scenarios(call_llm, ui_context, module_name):
    prompt = scenario_prompt(
        ui_context=json.dumps(ui_context, indent=2),
        module_name=module_name
    )

    messages = [
        {"role": "system", "content": prompt}
    ]

    return call_llm(messages)
