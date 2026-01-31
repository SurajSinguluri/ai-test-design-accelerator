def map_requirements_to_scenarios(requirements: list, scenarios: list):
    """
    Lightweight heuristic mapping between requirements and scenarios
    """

    trace_map = {}

    for idx, req in enumerate(requirements, start=1):
        key = f"REQ-{idx}"
        trace_map[key] = {
            "text": req,
            "mapped_scenarios": []
        }

        for sc in scenarios:
            # simple keyword overlap
            if any(word.lower() in sc.lower() for word in req.split()[:5]):
                trace_map[key]["mapped_scenarios"].append(sc)

    return trace_map
