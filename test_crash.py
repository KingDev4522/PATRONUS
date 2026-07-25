import traceback

def test():
    try:
        raise KeyError('\n "findings"')
    except Exception as e:
        print(f"Agent crashed: {str(e)}")

test()
