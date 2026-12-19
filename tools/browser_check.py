"""Optional real-browser layout and behavior checks. pip install playwright; playwright install chromium."""
from pathlib import Path
import functools,threading
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from playwright.sync_api import sync_playwright
from build import ROOT,build
def main():
    build();server=ThreadingHTTPServer(("127.0.0.1",0),functools.partial(SimpleHTTPRequestHandler,directory=str(ROOT/"public")))
    thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start();url=f"http://127.0.0.1:{server.server_address[1]}"
    output=ROOT/".local-backups"/"browser-check";output.mkdir(parents=True,exist_ok=True)
    try:
        with sync_playwright() as p:
            browser=p.chromium.launch()
            for width in [320,390,768,1024,1440]:
                context=browser.new_context(viewport={"width":width,"height":900},color_scheme="light")
                page=context.new_page();errors=[];page.on("pageerror",lambda err:errors.append(str(err)))
                for lang in ["en","tr"]:
                    for name in ["index","about","research","publications","software","contact","cv"]:
                        page.goto(url+("/tr/" if lang=="tr" else "/")+name+".html",wait_until="networkidle")
                        assert page.locator("main h1").count()==1,(lang,name)
                        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"),(width,lang,name,"horizontal overflow")
                        page.locator("#theme-toggle").click()
                        assert page.locator("html").get_attribute("data-theme")=="dark"
                        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                        if width in [390,1440] and name in ["index","software","publications"]:
                            page.screenshot(path=str(output/f"{width}-{lang}-{name}-dark.png"),full_page=True)
                        page.locator("#theme-toggle").click()
                        assert page.locator("html").get_attribute("data-theme")=="light"
                        if width in [390,1440] and name in ["index","software","publications"]:
                            page.screenshot(path=str(output/f"{width}-{lang}-{name}-light.png"),full_page=True)
                        if width<=900:
                            page.locator("#menu-toggle").click();assert page.locator("#menu-toggle").get_attribute("aria-expanded")=="true"
                            page.keyboard.press("Escape");assert page.locator("#menu-toggle").get_attribute("aria-expanded")=="false"
                        page.locator(".lang-switch").click();assert page.locator("html").get_attribute("lang")!=lang
                    assert not errors,errors
                context.close()
            browser.close()
    finally:server.shutdown();server.server_close();thread.join()
    print("Browser checks passed; screenshots:",output)
if __name__=="__main__":main()
