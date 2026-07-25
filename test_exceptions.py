import json

try:
    raise KeyError('\n "findings"')
except Exception as e:
    print("KeyError:", repr(str(e)))

try:
    raise AttributeError('\n "findings"')
except Exception as e:
    print("AttributeError:", repr(str(e)))

try:
    raise ValueError('\n "findings"')
except Exception as e:
    print("ValueError:", repr(str(e)))

try:
    import json
    data = json.loads('{"fallback": "Gemini API error (Check API Key). Relying on local NLP."}')
    print(data.get("findings", []))
except Exception as e:
    print(e)
