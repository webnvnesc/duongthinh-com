import os, ssl, http.cookiejar, urllib.request, urllib.parse, urllib.error, re, json, sys

BASE = os.environ.get("WP_BASE_URL", "https://duongthinhinterior.vn").rstrip("/")
USER = os.environ.get("WP_ADMIN_USERNAME", "")
PASSWORD = os.environ.get("WP_ADMIN_PASSWORD", "")

jar = http.cookiejar.CookieJar()
opener = urllib.request.build_opener(
    urllib.request.HTTPCookieProcessor(jar),
    urllib.request.HTTPSHandler(context=ssl.create_default_context()),
)

def req(path, data=None, nonce=None, json_body=None, timeout=15):
    headers = {"User-Agent": "FooterUpdater/1.0", "Accept": "application/json,text/html,*/*"}
    body = data
    if json_body is not None:
        body = json.dumps(json_body, ensure_ascii=False).encode("utf-8")
        headers["Content-Type"] = "application/json; charset=utf-8"
    elif data is not None:
        headers["Content-Type"] = "application/x-www-form-urlencoded"
    if nonce:
        headers["X-WP-Nonce"] = nonce
    request = urllib.request.Request(BASE + path, data=body, headers=headers)
    try:
        with opener.open(request, timeout=timeout) as response:
            return response.status, response.url, response.read(3000000).decode("utf-8", "replace")
    except urllib.error.HTTPError as exc:
        return exc.code, exc.url, exc.read(1000000).decode("utf-8", "replace")

if not USER or not PASSWORD:
    sys.exit("FAIL missing WordPress credentials")

req("/wp-login.php")
form = urllib.parse.urlencode({
    "log": USER,
    "pwd": PASSWORD,
    "wp-submit": "Log In",
    "redirect_to": BASE + "/wp-admin/",
    "testcookie": "1",
}).encode()
req("/wp-login.php", data=form)
if not any(c.name.startswith(("wordpress_logged_in_", "wordpress_sec_")) for c in jar):
    sys.exit("FAIL login")

status, _, nonce = req("/wp-admin/admin-ajax.php?action=rest-nonce")
nonce = nonce.strip()
if status != 200 or not re.fullmatch(r"[0-9a-f]{8,12}", nonce):
    sys.exit("FAIL nonce")

status, _, raw = req("/wp-json/wp/v2/widgets/text-2?context=edit", nonce=nonce)
if status != 200:
    sys.exit("FAIL get widget")
widget = json.loads(raw)
instance = (widget.get("instance") or {}).get("raw")
if not isinstance(instance, dict):
    sys.exit("FAIL raw widget instance unavailable")

old_text = str(instance.get("text", ""))
target = "TuyenDung@DuongThinhHouse.vn"
if target not in old_text:
    print("INFO target email already absent")
    new_text = old_text
else:
    new_text = old_text.replace("\r\n\r\n" + target, "")
    new_text = new_text.replace("\n\n" + target, "")
    new_text = new_text.replace(target, "")
    new_text = re.sub(r"\n{3,}", "\n\n", new_text)

old_css = "<style>.copyright-footer{display:none!important;}</style>"
new_css = "<style>.absolute-footer{display:none!important;}</style>"
if old_css in new_text:
    new_text = new_text.replace(old_css, new_css)
elif new_css not in new_text:
    new_text += "\r\n\r\n" + new_css

new_instance = dict(instance)
new_instance["text"] = new_text
status, _, response = req(
    "/wp-json/wp/v2/widgets/text-2",
    nonce=nonce,
    json_body={"instance": {"raw": new_instance}},
)
print("UPDATE_HTTP", status)
if status != 200:
    print(response[:1000])
    sys.exit("FAIL widget update")

saved = ((json.loads(response).get("instance") or {}).get("raw") or {}).get("text", "")
rest_checks = {
    "primary_email_kept": "noithatduongthinh@gmail.com" in saved,
    "recruitment_email_removed": target not in saved,
    "hotline_kept": "0332 958 546" in saved,
    "website_kept": "https://duongthinhinterior.vn" in saved,
    "absolute_footer_hidden": ".absolute-footer{display:none!important;}" in saved,
    "old_copyright_rule_removed": ".copyright-footer{display:none!important;}" not in saved,
}
print("REST_VERIFY", rest_checks)
if not all(rest_checks.values()):
    sys.exit("FAIL REST verification")

status, url, home = req("/", timeout=20)
m = re.search(r'(?is)<footer\b[^>]*id=["\']footer["\'][^>]*>(.*?)</footer>', home)
if not m:
    sys.exit("FAIL footer not found")
footer = m.group(0)
live_checks = {
    "primary_email_kept": "noithatduongthinh@gmail.com" in footer,
    "recruitment_email_removed": target not in footer,
    "hotline_kept": "0332 958 546" in footer,
    "website_kept": "https://duongthinhinterior.vn" in footer,
    "absolute_footer_hidden": ".absolute-footer{display:none!important;}" in footer.replace(" ", ""),
    "old_copyright_rule_removed": ".copyright-footer{display:none!important;}" not in footer.replace(" ", ""),
    "copyright_text_preserved": "Copyright 2026" in footer and "Đường Thịnh Design Decor" in footer,
}
print("PUBLIC_HTTP", status, url)
print("FOOTER_VERIFY", live_checks)
if status != 200 or not all(live_checks.values()):
    sys.exit("FAIL live verification")

print("SUCCESS absolute footer hidden with single reversible rule")
