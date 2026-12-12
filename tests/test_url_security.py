
from app.tools.website_research import is_safe_url

print("Google:", is_safe_url("https://www.google.com"))
print("Example:", is_safe_url("https://example.com"))
print("Localhost:", is_safe_url("http://localhost"))
print("Private IP:", is_safe_url("http://127.0.0.1"))
print("Invalid scheme:", is_safe_url("file:///etc/passwd"))
