import os
import re

PROMPTS_DIR = r"C:\Users\Debjeet Mazumder\Desktop\Coding\C Code Runner\PATRONUS\backend\prompts"

for filename in os.listdir(PROMPTS_DIR):
    if not filename.endswith(".txt"):
        continue
        
    filepath = os.path.join(PROMPTS_DIR, filename)
    with open(filepath, "r", encoding="utf-8") as f:
        content = f.read()
        
    # We want to replace { and } with {{ and }} but ONLY if they are not part of an existing placeholder like {timestamps}
    # Actually, it's easier to manually review the files since there are only 8.
    print(f"--- {filename} ---")
    print(content)
