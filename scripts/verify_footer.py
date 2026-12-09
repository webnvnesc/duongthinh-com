import re, ssl, sys, urllib.request

URL = "https://duongthinhinterior.vn/"
req = urllib.request.Request(URL, headers={"User-Agent":"Mozilla/5.0 FooterVerifier/1.0"})
with urllib.request.urlopen(req, timeout=20, context=ssl.create_default_context()) as r:
    html = r.read(4000000).decode("utf-8","replace")
    print("HTTP", r.status, r.url)

m = re.search(r'(?is)<footer\b[^>]*id=["\']footer["\'][^>]*>(.*?)</footer>', html)
if not m:
    sys.exit("FAIL footer not found")
footer = m.group(0)
checks = {
    "address": "Số 99, Đường N3D, Phân khu Soho, KĐT Global City, P.Bình Trưng, TP.HCM" in footer,
    "new_hotline": "0332 958 546" in footer,
    "old_hotline_absent": "0934 025 150" not in footer,
    "new_website": "https://duongthinhinterior.vn" in footer,
    "old_website_absent": "www.duongthinh.com" not in footer,
    "absolute_footer_hidden": ".absolute-footer{display:none!important;}" in footer.replace(" ",""),
    "old_copyright_rule_removed": ".copyright-footer{display:none!important;}" not in footer.replace(" ",""),
    "copyright_text_preserved": "Copyright 2026" in footer and "Đường Thịnh Design Decor" in footer,
    "primary_email_kept": "noithatduongthinh@gmail.com" in footer,
    "recruitment_email_removed": "TuyenDung@DuongThinhHouse.vn" not in footer,
}
print("FOOTER_VERIFY", checks)
for pattern in ["VP làm việc:", "Hotline:", "Website:", "absolute-footer", "Copyright 2026"]:
    i = footer.lower().find(pattern.lower())
    if i >= 0:
        print("SNIPPET", pattern, re.sub(r"\s+"," ",footer[max(0,i-200):i+500])[:800])
if not all(checks.values()):
    sys.exit("FAIL footer verification")
print("SUCCESS footer verification")

# Trigger live verification after workflow registration.
# Verify workflow is active.
