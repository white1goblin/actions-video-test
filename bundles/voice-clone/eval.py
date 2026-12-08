# eval.py OUTDIR REFS_DIR  -> OUTDIR/eval.json : Persian ASR (faster-whisper medium) + speaker similarity (resemblyzer) + median F0
import sys, os, json, glob, subprocess, tempfile
import numpy as np, librosa
from resemblyzer import VoiceEncoder, preprocess_wav
from faster_whisper import WhisperModel
from huggingface_hub import hf_hub_download
out, refs = sys.argv[1], sys.argv[2]
def load16(p):
    t = tempfile.mktemp(suffix=".wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", p, "-ac", "1", "-ar", "16000", t], check=True)
    y, _ = librosa.load(t, sr=16000); os.remove(t); return y
enc = VoiceEncoder("cpu")
emb = lambda p: enc.embed_utterance(preprocess_wav(load16(p), 16000))
def f0(p):
    y = load16(p); f, v, _ = librosa.pyin(y, fmin=70, fmax=600, sr=16000)
    f = f[~np.isnan(f)]; return round(float(np.median(f)), 1) if len(f) else None
ref = os.path.join(out, "reference.wav"); er = emb(ref)
raw = sorted(glob.glob(os.path.join(refs, "*")))
eraw = {os.path.basename(p): emb(p) for p in raw}
cos = lambda a, b: round(float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b))), 3)
res = {"reference_f0": f0(ref), "baselines": {}, "items": {}}
names = list(eraw)
for i in range(len(names)):
    for j in range(i + 1, len(names)):
        res["baselines"][f"user {names[i]} vs {names[j]} (same-speaker ceiling)"] = cos(eraw[names[i]], eraw[names[j]])
other = hf_hub_download("ramin-mahmoodi/Chatterbox-Persian-Expressive", "samples/05_shokoofandeh_expressive.wav")
res["baselines"]["reference vs other female dubber sample (different-speaker floor)"] = cos(er, emb(other))
asr = WhisperModel("medium", device="cpu", compute_type="int8")
for p in sorted(glob.glob(os.path.join(out, "*.wav"))):
    n = os.path.basename(p)
    segs, _ = asr.transcribe(p, language="fa", beam_size=5)
    e = emb(p)
    res["items"][n] = {"asr": " ".join(s.text.strip() for s in segs), "sim_ref": cos(e, er),
                       "sim_raw": {k: cos(e, v) for k, v in eraw.items()}, "f0_median": f0(p)}
    print(n, res["items"][n], flush=True)
json.dump(res, open(os.path.join(out, "eval.json"), "w"), ensure_ascii=False, indent=1)
