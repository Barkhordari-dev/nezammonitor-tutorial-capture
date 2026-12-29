import json, os, soundfile as sf
from huggingface_hub import hf_hub_download
from persian_tts_engine import PersianCommercialTTS
ckpt = hf_hub_download("ramin-mahmoodi/Chatterbox-Persian-Expressive", "t3_fa_expressive.safetensors")
ref = hf_hub_download("ramin-mahmoodi/Chatterbox-Persian-Expressive", "samples/01_mana_cinema.wav")
tts = PersianCommercialTTS(ckpt, device="cpu", load_ezafe=False)
segs = json.load(open("segments.json", encoding="utf-8"))
os.makedirs("tts-out", exist_ok=True)
for s in segs:
    path = f"tts-out/{s['hash']}.wav"
    if os.path.exists(path):
        continue
    wav = tts.synthesize(s["text"], audio_prompt_path=ref, exaggeration=0.42,
                         cfg_weight=0.50, temperature=0.58, auto_ezafe=False)
    sf.write(path, wav, 24000)
    print("done", s["i"], flush=True)
print("TTS_ALL_DONE")
