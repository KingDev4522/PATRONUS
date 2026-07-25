import os

PROMPTS_DIR = r"C:\Users\Debjeet Mazumder\Desktop\Coding\C Code Runner\PATRONUS\backend\prompts"

for filename in os.listdir(PROMPTS_DIR):
    if not filename.endswith(".txt"):
        continue
        
    filepath = os.path.join(PROMPTS_DIR, filename)
    with open(filepath, "r", encoding="utf-8") as f:
        content = f.read()
        
    if "{" in content:
        # replace { with {{, } with }}
        # But we need to exclude {timestamps}, {audio_verdict}, {audio_windows} in mod1_find_flaws.txt
        # So we'll do:
        content = content.replace("{", "{{").replace("}", "}}")
        content = content.replace("{{timestamps}}", "{timestamps}")
        content = content.replace("{{audio_verdict}}", "{audio_verdict}")
        content = content.replace("{{audio_windows}}", "{audio_windows}")
        
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(content)
        print(f"Fixed {filename}")
