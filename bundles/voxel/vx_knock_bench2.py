# Speed bench round 2: profiles fast (r4 pick), fast2 (no mesh-light sampling, 3 bounces, 8 transparent), lite (fast2 + composited mist fog).
import os
os.environ.setdefault("BENCH", "fast,fast2,lite")
__file__ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "vx_knock.py")
exec(open(__file__).read())
