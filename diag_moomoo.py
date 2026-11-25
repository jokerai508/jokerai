import sys, subprocess, importlib.util
print("EXECUTABLE:", sys.executable)
print("VERSION:", sys.version)
print("moomoo spec:", importlib.util.find_spec("moomoo"))
try:
    import moomoo
    print("moomoo import OK, version:", getattr(moomoo, "__version__", "?"))
except Exception as e:
    print("moomoo import FAILED:", type(e).__name__, e)
print("--- pip show moomoo-api ---")
subprocess.run(["pip", "show", "moomoo-api"])
