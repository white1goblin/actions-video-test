# gen.py REF_WAV JOBS_JSON OUTDIR TAKES
# Chatterbox Multilingual + ramin-mahmoodi/Chatterbox-Persian-Expressive t3 (MIT), CPU.
import json, sys, os, time, re
import numpy as np, torch, soundfile as sf
from huggingface_hub import hf_hub_download
from safetensors.torch import load_file
torch.set_num_threads(os.cpu_count() or 4)
REPO = "ramin-mahmoodi/Chatterbox-Persian-Expressive"
eng = hf_hub_download(REPO, "persian_tts_engine.py"); sys.path.insert(0, os.path.dirname(eng))
import persian_tts_engine as pe
from chatterbox import mtl_tts
ref, jobs_path, out, takes = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])
os.makedirs(out, exist_ok=True)
t0 = time.time()
pe.patch_chatterbox_runtime()   # 240 ms loop guard + Persian '؟' punc fix
model = mtl_tts.ChatterboxMultilingualTTS.from_pretrained(device="cpu")
sd = load_file(hf_hub_download(REPO, "t3_fa_expressive.safetensors"), device="cpu")
sd = {k: v for k, v in sd.items() if not k.startswith("patched_model.")}
model.t3.load_state_dict(sd, strict=True); model.t3.eval()
log = {"load_s": round(time.time() - t0, 1), "items": []}
print("model loaded", log["load_s"], "s", flush=True)
jobs = json.load(open(jobs_path))
prepared = None
for j in jobs:
    for k in range(takes):
        seed = 1000 + k
        torch.manual_seed(seed); np.random.seed(seed)
        ex = float(j.get("exaggeration", 0.5))
        if prepared != ex:
            model.prepare_conditionals(ref, exaggeration=ex); prepared = ex
        text = pe.normalize_fa(j["text"])
        t1 = time.time()
        with torch.inference_mode():
            wav = model.generate(text, language_id=None, audio_prompt_path=None, exaggeration=ex,
                                 cfg_weight=float(j.get("cfg_weight", 0.5)), temperature=float(j.get("temperature", 0.6)),
                                 repetition_penalty=float(j.get("repetition_penalty", 1.6)), min_p=float(j.get("min_p", 0.05)))
        w = wav.squeeze().cpu().numpy().astype(np.float32)
        nz = np.where(np.abs(w) > 0.008)[0]
        if len(nz): w = w[max(0, nz[0] - 600): min(len(w), nz[-1] + 1100)]
        pk = float(np.max(np.abs(w))) if len(w) else 0
        if pk > 0.01: w = w * (0.9 / pk)
        name = f"{j['name']}_t{k+1}"
        sf.write(os.path.join(out, name + ".wav"), w, 24000)
        it = dict(j, file=name + ".wav", seed=seed, dur_s=round(len(w) / 24000, 2), gen_s=round(time.time() - t1, 1))
        log["items"].append(it); print(it, flush=True)
log["total_s"] = round(time.time() - t0, 1)
json.dump(log, open(os.path.join(out, "log.json"), "w"), ensure_ascii=False, indent=1)
