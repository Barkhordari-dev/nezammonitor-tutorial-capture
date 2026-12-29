import soundfile as sf
from huggingface_hub import hf_hub_download
from persian_tts_engine import PersianCommercialTTS

ckpt = hf_hub_download("ramin-mahmoodi/Chatterbox-Persian-Expressive",
                       "t3_fa_expressive.safetensors")
ref = hf_hub_download("ramin-mahmoodi/Chatterbox-Persian-Expressive",
                      "samples/01_mana_cinema.wav")
tts = PersianCommercialTTS(ckpt, device="cpu", load_ezafe=False)
sentences = [
    "به آموزشِ NezamMonitor Pro، نسخهٔ Android، خوش آمدید؛ برنامه‌ای برای مهندسانِ ناظرِ نظامِ مهندسیِ یزد.",
    "پرونده‌ها، حَقُّ‌الزَّحْمِه‌ها و گزارش‌ها را با این برنامه همیشه روی گوشی دارید.",
    "نسخهٔ Android را از GitHub دانلود کنید، فایلِ APK را نصب کنید و پوشهٔ template را کنارِ فایلِ اجرایی نگه دارید.",
    "شمارهٔ عضویت و رمزِ عبورِ سامانه را اینجا می‌زنید؛ رمز نقطه‌ای دیده می‌شود.",
]
import os
os.makedirs("tts-out", exist_ok=True)
for i, s in enumerate(sentences):
    wav = tts.synthesize(s, audio_prompt_path=ref, exaggeration=0.42,
                         cfg_weight=0.50, temperature=0.58, auto_ezafe=False)
    sf.write(f"tts-out/test-{i}.wav", wav, 24000)
    print("done", i, flush=True)
print("TTS_TEST_DONE")
