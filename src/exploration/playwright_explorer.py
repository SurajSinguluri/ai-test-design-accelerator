# explorer.py

from playwright.sync_api import sync_playwright
from bs4 import BeautifulSoup
import time
import json

def explore_application(url):
    """
    Dynamically explore a web page and return structured JSON:
    - Page info: URL + title
    - Elements: inputs, buttons, links, checkboxes, radios
    Filters hidden/empty elements and waits for JS-rendered SPAs.
    """
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        page.goto(url, wait_until="networkidle")  # Wait for network requests to finish

        # Optional: wait for main form or body to render
        try:
            page.wait_for_selector("body", timeout=10000)
        except:
            print("Warning: body did not load fully within 10s")

        # Wait additional time for JS-rendered inputs (React / SPA)
        page.wait_for_timeout(2000)  # 2 seconds

        # Get the full page content after JS execution
        html = page.content()
        soup = BeautifulSoup(html, "html.parser")

        # Page info
        page_info = {"url": page.url, "title": page.title()}

        # Helper function to get element identifier
        def get_identifier(el):
            if el.name == "input" and el.get("type") == "hidden":
                return None
            return (
                el.get("id")
                or el.get("name")
                or el.get("placeholder")
                or el.get("aria-label")
                or (el.get_text().strip() if el.get_text() else None)
                or "unknown"
            )

        # Inputs: input, textarea, select
        input_tags = soup.find_all(["input", "textarea", "select"])
        inputs = [get_identifier(i) for i in input_tags if get_identifier(i)]
        inputs = list(dict.fromkeys(inputs))  # Remove duplicates

        # Buttons: button tags and role=button
        button_tags = soup.find_all("button")
        role_buttons = soup.find_all(attrs={"role": "button"})
        buttons = [get_identifier(b) for b in button_tags + role_buttons if get_identifier(b)]
        buttons = list(dict.fromkeys(buttons))

        # Links
        links = [get_identifier(a) for a in soup.find_all("a") if get_identifier(a)]
        links = [l for l in links if l.lower() != "unknown"]
        links = list(dict.fromkeys(links))

        # Checkboxes / Radios
        checkboxes = [get_identifier(c) for c in soup.find_all("input", {"type": "checkbox"}) if get_identifier(c)]
        checkboxes = list(dict.fromkeys(checkboxes))

        radios = [get_identifier(r) for r in soup.find_all("input", {"type": "radio"}) if get_identifier(r)]
        radios = list(dict.fromkeys(radios))

        browser.close()

        exploration_data = {
            "pages": [page_info],
            "elements": {
                "inputs": inputs,
                "buttons": buttons,
                "links": links,
                "checkboxes": checkboxes,
                "radios": radios
            }
        }

        return exploration_data


# --------------------------
# Example usage
# --------------------------
if __name__ == "__main__":
    url = "https://opensource-demo.orangehrmlive.com/web/index.php/auth/login"
    data = explore_application(url)
    print(json.dumps(data, indent=4))
