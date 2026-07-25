try:
    raise KeyError('\n "findings"')
except Exception as e:
    print("Agent crashed:", str(e))
