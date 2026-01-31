# src/exploration/mcp_explorer.py

import argparse
import asyncio
from playwright.async_api import async_playwright
import json
from urllib.parse import urljoin, urlparse
import sys


def clean(values):
    """Remove duplicates and 'unknown' labels safely"""
    cleaned = []
    for v in values:
        if not v: continue
        # Use f-string to avoid potential 'str' shadowing issues
        val = f"{v}".strip()
        if val and val.lower() != 'unknown':
            cleaned.append(val)
    return list(dict.fromkeys(cleaned))


async def extract_elements(page):
    """Deep extraction: handles frames, shadow DOM, and icon-based buttons/links"""
    # Wait for the page to be 'mostly' ready
    try:
        await page.wait_for_selector('body', timeout=10000)
        await page.wait_for_timeout(2000) # Settle
    except:
        sys.stderr.write("   ⚠️ Warning: Page body not detected within 10s.\n")

    extraction_script = """
    () => {
        const results = { inputs: [], buttons: [], links: [], checkboxes: [], radios: [] };
        
        const getLabel = (el) => {
            // 1. Check for explicit aria-label
            const aria = el.getAttribute('aria-label') || el.getAttribute('aria-labelledby');
            if (aria && aria.length > 2) return aria;

            // 2. Check for associated <label> tag
            if (el.id) {
                const label = document.querySelector(`label[for="${el.id}"]`);
                if (label && label.innerText.trim()) return label.innerText.trim();
            }

            // 3. Check for parent <label> wrapping
            const parentLabel = el.closest('label');
            if (parentLabel && parentLabel.innerText.trim()) return parentLabel.innerText.trim();

            // 4. Check for preceding text or siblings (common in dashboards)
            const parent = el.parentElement;
            if (parent && parent.innerText.trim().length < 50) {
                 const text = parent.innerText.replace(el.innerText || '', '').trim();
                 if (text.length > 2) return text;
            }

            // 5. Traditional fallbacks
            return (
                el.placeholder || 
                el.name || 
                el.title || 
                el.getAttribute('value') || 
                ''
            ).trim().split('\\n')[0];
        };

        const processDoc = (doc) => {
            // Inputs
            doc.querySelectorAll('input:not([type="hidden"]), textarea, select').forEach(el => {
                const type = el.getAttribute('type');
                const label = getLabel(el);
                if (!label) return;
                
                if (type === 'checkbox') results.checkboxes.push(label);
                else if (type === 'radio') results.radios.push(label);
                else results.inputs.push(label);
            });

            // Buttons (Aggressive icon/aria check)
            doc.querySelectorAll('button, [role="button"], input[type="submit"], .btn, .oxd-button').forEach(el => {
                const label = getLabel(el);
                if (label && label.length > 1) results.buttons.push(label);
            });

            // Links (Harvest text for UI context)
            doc.querySelectorAll('a, [role="link"], .oxd-main-menu-item').forEach(el => {
                const label = getLabel(el);
                if (label && label.length > 1) results.links.push(label);
            });

            // Traverse Shadow Root
            doc.querySelectorAll('*').forEach(el => {
                if (el.shadowRoot) processDoc(el.shadowRoot);
            });
        };

        processDoc(document);
        return results;
    }
    """

    # Extract from main frame
    try:
        data = await page.evaluate(extraction_script)
    except Exception as e:
        sys.stderr.write(f"   ⚠️ JS Extraction Failed: {e}\n")
        data = { "inputs": [], "buttons": [], "links": [], "checkboxes": [], "radios": [] }

    # Extract from all sub-frames
    for frame in page.frames[1:]:
        try:
            f_data = await frame.evaluate(extraction_script)
            if not f_data: continue
            for key in ["inputs", "buttons", "links", "checkboxes", "radios"]:
                data[key].extend(f_data.get(key, []))
        except:
            continue

    data["title"] = await page.title()
    data["url"] = page.url
    
    sys.stderr.write(f"   ∟ Discovery: I:{len(data['inputs'])} B:{len(data['buttons'])} L:{len(data['links'])}\n")
    return data


async def attempt_login(page, username, password):
    """Robust heuristic login"""
    if not username or not password: return False
    try:
        inputs = await page.query_selector_all('input')
        u, p = None, None
        for i in inputs:
            t = (await i.get_attribute('type') or "").lower()
            n = (await i.get_attribute('name') or "").lower()
            if any(k in n for k in ['user', 'login', 'email']) and t != 'password': u = i
            if t == 'password' or 'pass' in n: p = i

        if u and p:
            await u.fill(username)
            await p.fill(password)
            btn = await page.query_selector('button[type="submit"], .oxd-button, button:has-text("Login")')
            if btn:
                await btn.click()
                await page.wait_for_load_state("networkidle", timeout=15000)
                await page.wait_for_timeout(5000)
                return True
    except: pass
    return False


async def explore_application(url, username=None, password=None, depth=2, debug=False):
    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch(headless=not debug)
        context = await browser.new_context(viewport={'width': 1280, 'height': 800})
        page = await context.new_page()

        sys.stderr.write(f"🚀 Launching: {url}\n")
        await page.goto(url, wait_until="networkidle", timeout=40000)

        if username and password:
            sys.stderr.write("🔑 Logging in...\n")
            await attempt_login(page, username, password)
            await page.wait_for_timeout(5000) # Settle after redirect

        # Reset state for post-login environment
        visited = set()
        to_visit = [page.url]
        
        all_data = {
            "pages": [],
            "ui_elements": {k: [] for k in ["inputs", "buttons", "links", "checkboxes", "radios"]}
        }

        base_netloc = urlparse(url).netloc.split(':')[0]

        max_pages = 10
        count = 0

        while to_visit and count < max_pages:
            curr = to_visit.pop(0)
            norm = curr.rstrip('/')
            if norm in visited: continue
            visited.add(norm)

            try:
                sys.stderr.write(f"🌐 [{count+1}/{max_pages}] {norm}\n")
                if page.url.rstrip('/') != norm:
                    # Use goto for new pages, but allow some time for SPAs
                    try:
                        await page.goto(norm, wait_until="networkidle", timeout=30000)
                    except:
                        pass
                    await page.wait_for_timeout(3000)

                p_data = await extract_elements(page)
                all_data["pages"].append({"url": p_data["url"], "title": p_data["title"]})
                
                for key in all_data["ui_elements"]:
                    all_data["ui_elements"][key].extend(p_data[key])

                # Harvest internal links for next steps
                hrefs = await page.evaluate("() => Array.from(document.querySelectorAll('a')).map(a => a.href)")
                for h in hrefs:
                    if not h or not h.startswith('http'): continue
                    t_netloc = urlparse(h).netloc.split(':')[0]
                    if t_netloc == base_netloc or t_netloc.endswith('.' + base_netloc):
                        if h.rstrip('/') not in visited:
                            to_visit.append(h)

                count += 1
            except Exception as e:
                sys.stderr.write(f"   ⚠️ Error: {e}\n")

        for key in all_data["ui_elements"]:
            all_data["ui_elements"][key] = clean(all_data["ui_elements"][key])

        sys.stderr.write(f"🎯 Done. Captured {len(all_data['pages'])} pages.\n")
        await browser.close()
        return all_data


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", required=True)
    parser.add_argument("--username", default=None)
    parser.add_argument("--password", default=None)
    parser.add_argument("--depth", type=int, default=1)
    parser.add_argument("--debug", action="store_true")
    args = parser.parse_args()

    try:
        result = asyncio.run(explore_application(args.url, args.username, args.password, args.depth, args.debug))
        print(json.dumps(result))
    except Exception as e:
        print(json.dumps({"error": f"{e}"}))

if __name__ == "__main__":
    main()
