# Check frames with the high-quality final settings ("old" profile: real volume fog everywhere, 16 samples, motion blur on every shot, all torch lights).
import os
os.environ["PROFILE"] = "old"
__file__ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "vx_knock.py")
exec(open(__file__).read())
