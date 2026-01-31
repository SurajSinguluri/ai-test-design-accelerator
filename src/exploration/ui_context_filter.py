import json


def normalize(text: str) -> str:
    return text.lower().strip()


MODULE_KEYWORDS = {
    "login": ["login", "log in", "sign in", "username", "user name", "email", "password", "pwd", "remember", "forgot"],
    "register": ["register", "sign up", "signup", "create account", "email", "password", "confirm"],
    "search": ["search", "find", "lookup", "query"],
    "dashboard": ["dashboard", "home", "stats", "overview", "summary", "activity"],
    "profile": ["profile", "account", "my account", "personal info", "avatar", "me"],
    "settings": ["settings", "preferences", "config", "configuration", "setup", "options", "admin"],
    "users": ["users", "employees", "members", "staff", "customers", "user management", "directory"],
    "reports": ["reports", "analytics", "charts", "data", "export", "logs", "history"],
    "inventory": ["inventory", "products", "items", "stock", "catalog", "warehouse"],
    "payments": ["payments", "billing", "subscription", "pricing", "cards", "checkout", "cart", "orders"],
    "support": ["support", "help", "faq", "contact", "tickets", "docs", "documentation"]
}


def detect_module(user_prompt: str) -> str:
    prompt = user_prompt.lower()
    for module in MODULE_KEYWORDS:
        if module in prompt:
            return module
    return "generic"


def detect_available_modules(ui_context: dict) -> list:
    """
    Look at the UI context (elements + page metadata) and suggest which modules might be present.
    """
    detected = []
    elements = ui_context.get("ui_elements", {})
    pages = ui_context.get("pages", [])
    
    # 1. Check all page titles and URLs (Very strong indicators)
    page_context = " ".join([p.get("title", "") + " " + p.get("url", "") for p in pages]).lower()
    
    # 2. Check interactive elements
    element_context = " ".join([
        " ".join(elements.get("inputs", [])),
        " ".join(elements.get("buttons", [])),
        " ".join(elements.get("links", [])),
    ]).lower()

    full_context = page_context + " " + element_context

    for module, keywords in MODULE_KEYWORDS.items():
        if any(kw in full_context for kw in keywords):
            detected.append(module.capitalize())
    
    # Add a catch-all if nothing detected
    if not detected:
        detected = ["General"]
    
    # Sort and ensure unique
    return sorted(list(set(detected)))


def filter_ui_context(ui_context: dict, user_prompt: str) -> dict:
    """
    ui_context = normalized output from schema.py
    """

    module = detect_module(user_prompt)
    keywords = MODULE_KEYWORDS.get(module, [])

    # ✅ FIX: unwrap ui_elements
    elements = ui_context.get("ui_elements", {})

    def match(items):
        if not keywords: # If generic, don't filter (fallback to broader set)
            return items[:15] # Return first 15 as sample
        
        matched = []
        for item in items:
            item_norm = normalize(item)
            if any(keyword in item_norm for keyword in keywords):
                matched.append(item)
        return matched

    filtered_context = {
        "inputs": match(elements.get("inputs", [])),
        "buttons": match(elements.get("buttons", [])),
        "links": match(elements.get("links", [])),
        "checkboxes": match(elements.get("checkboxes", [])),
        "radios": match(elements.get("radios", [])),
    }

    # 🚨 FINAL FALLBACK: If filtering produced absolutely nothing, give the LLM a generic sample
    # so it has at least some grounding.
    total_found = sum(len(v) for v in filtered_context.values())
    if total_found == 0:
        filtered_context = {
            "inputs": elements.get("inputs", [])[:10],
            "buttons": elements.get("buttons", [])[:10],
            "links": elements.get("links", [])[:5],
            "checkboxes": elements.get("checkboxes", [])[:5],
            "radios": elements.get("radios", [])[:5]
        }

    # 🔎 STEP 8 DEBUG LOG (AUTHORITATIVE)
    print("\n🔎 STEP 8 — FILTERED UI CONTEXT SENT TO LLM")
    print(f"🧩 Module Detected: {module}")
    print(f"📊 Element Count: {sum(len(v) for v in filtered_context.values())}")

    return filtered_context
