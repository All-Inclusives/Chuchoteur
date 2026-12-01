import uiautomation as a
with a.UIAutomationInitializerInThread():
    c = a.GetFocusedControl()
    print("focus:", c)
    try:
        p = c.GetPattern(a.PatternId.TextPattern)
        print("pattern:", p)
        print("methods:", [m for m in dir(p) if "Select" in m or "Text" in m])
    except Exception as e:
        print("pattern KO:", e)
