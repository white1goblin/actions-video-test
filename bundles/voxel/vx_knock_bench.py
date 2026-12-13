# Speed bench for "Knock Knock": renders every frame once per speed profile in the same Blender process (same runner = fair timing).
# Output NNNN_<profile>.png; log lines "FRAME f SHOT s PROFILE p MB m RENDER_SECONDS t (setup render post)". Profiles: see vx_knock.py header.
import os
os.environ.setdefault("BENCH", "old,fog,fast")
__file__ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "vx_knock.py")
exec(open(__file__).read())
