import os
import re

file_path = r'f:\polman\sbd\day34\iot-dashboard.html'
with open(file_path, 'r', encoding='utf-8') as f:
    content = f.read()

# Extract style
style_match = re.search(r'<style>(.*?)</style>', content, flags=re.DOTALL)
if style_match:
    with open(r'f:\polman\sbd\day34\style.css', 'w', encoding='utf-8') as f:
        f.write(style_match.group(1).strip() + '\n')
    content = content[:style_match.start()] + '<link rel="stylesheet" href="style.css">' + content[style_match.end():]

# Extract script
script_match = re.search(r'<script>(.*?)</script>', content, flags=re.DOTALL)
if script_match:
    with open(r'f:\polman\sbd\day34\script.js', 'w', encoding='utf-8') as f:
        f.write(script_match.group(1).strip() + '\n')
    content = content[:script_match.start()] + '<script src="script.js"></script>' + content[script_match.end():]

with open(file_path, 'w', encoding='utf-8') as f:
    f.write(content)

print("Split completed successfully!")
