def normalize_ui_exploration(raw_data: dict) -> dict:
    """
    Normalize and validate UI exploration data
    before storing in session state.
    """

    if not raw_data:
        return {
            "pages": [],
            "ui_elements": {}
        }

    pages = raw_data.get("pages", [])
    ui_elements = raw_data.get("ui_elements", {})

    normalized_pages = []
    for page in pages:
        if page.get("url") and page.get("title"):
            normalized_pages.append(
                {
                    "url": page["url"],
                    "title": page["title"]
                }
            )

    allowed_elements = [
        "inputs",
        "buttons",
        "links",
        "checkboxes",
        "radios"
    ]

    normalized_elements = {}
    for key in allowed_elements:
        items = ui_elements.get(key, [])
        if isinstance(items, list):
            normalized_elements[key] = list(dict.fromkeys(filter(None, items)))
        else:
            normalized_elements[key] = []

    return {
        "pages": normalized_pages,
        "ui_elements": normalized_elements
    }
