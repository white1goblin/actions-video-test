# Speed bench round 3: r1-r3 settings ("old") vs the production pick ("auto"), same runner, every test frame.
import os
os.environ.setdefault("BENCH", "old,auto")
__file__ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "vx_knock.py")
exec(open(__file__).read())
