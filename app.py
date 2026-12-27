import asyncio
import hashlib
import json
import os
import re
import pandas as pd
import requests
import streamlit as st
from google import genai
from google.genai import types

# ==========================================
# KONFIGURASI HALAMAN & GAYA (PASTEL MINT)
# ==========================================
st.set_page_config(
    page_title="خريطة الإملاء — الوصل والفصل (الاستماعي)",
    page_icon="🎧",
    layout="centered",
)

st.markdown(
    """
    <style>
    .stApp { background-color: #f6faf8; }
    .hero-card {
        background: #ffffff;
        border: 1.5px solid #cde7dc;
        border-radius: 14px;
        padding: 18px 22px;
        margin-bottom: 14px;
    }
    .rtl-box {
        direction: rtl;
        text-align: right;
        font-size: 1.25rem;
        line-height: 2.0;
        background-color: #ffffff;
        border: 1.5px solid #b8e0d2;
        border-radius: 12px;
        padding: 16px 20px;
        margin: 10px 0 14px 0;
        color: #1c3831;
    }
    .stTextArea textarea, .stTextInput input {
        direction: rtl;
        text-align: right;
        font-size: 1.15rem !important;
    }
    .hint-bar {
        background-color: #e8f5ef;
        border-left: 4px solid #3d8b74;
        padding: 10px 14px;
        border-radius: 6px;
        font-size: 0.94rem;
        color: #1c3831;
        margin-bottom: 12px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

AUDIO_CACHE_DIR = os.path.join("audio_cache", "bab4_istimai")
os.makedirs(AUDIO_CACHE_DIR, exist_ok=True)

# ==========================================
# BANK AUDIO ISTIMAI (BAB 4 - الوصل والفصل)
# ==========================================
SOAL_ISTIMAI = {
    "المستوى ١ — المبتدئ (١٠ درجات)": {
        "kode": "lvl1",
        "bobot": 10,
        "items": [
            {"no": "1", "tts": "عَمَّ تَسْأَلُ؟", "kunci": "عَمَّ (عَنْ + مَا الاستفهامية)"},
            {"no": "2", "tts": "مِمَّا تَتَكَوَّنُ هَذِهِ الْفِكْرَةُ؟", "kunci": "مِمَّا (مِنْ + مَا الموصولة / الزائدة)"},
            {"no": "3", "tts": "أَلَّا تُهْمِلَ دُرُوسَكَ.", "kunci": "أَلَّا (أَنْ الناصبة + لَا النافية)"},
            {"no": "4", "tts": "إِلَّا تَحْضُرْ يَفُتْكَ الْخَيْرُ.", "kunci": "إِلَّا (إِنْ الشرطية + لَا)"},
            {"no": "5", "tts": "حِينَئِذٍ يَظْهَرُ الصَّوَابُ.", "kunci": "حِينَئِذٍ (حِينَ + إِذْ المنونة)"},
            {"no": "6", "tts": "أَشَرْتُ إِلَيْهِ أَنْ لَا يَتَأَخَّرَ.", "kunci": "أَنْ لَا (فصل وفق الضابط)"},
            {"no": "7", "tts": "قَرَأْتُ ثُلْثَ مِائَةٍ مِنَ الصَّفَحَاتِ.", "kunci": "ثُلْثَ مِائَةٍ (فصل الكسر المضاف)"},
            {"no": "8", "tts": "حَضَرَ أَرْبَعِمِائَةِ طَالِبٍ.", "kunci": "أَرْبَعِمِائَةٍ (وصل الآحاد بمائة)"},
            {"no": "9", "tts": "حَبَّذَا الِالْتِزَامُ بِالْمَوْعِدِ.", "kunci": "حَبَّذَا (حَبَّ + ذَا)"},
            {"no": "10", "tts": "فِيمَنْ تَثِقُ فِي هَذَا الْفَرِيقِ؟", "kunci": "فِيمَنْ (فِي + مَنْ)"},
        ],
        "catatan_penilaian": "Nilai ketepatan penulisan imla istimai pada 10 butir (1 poin/butir).",
    },
    "المستوى ٢ — المتوسط (٥ درجات)": {
        "kode": "lvl2",
        "bobot": 5,
        "items": [
            {"no": "1", "tts": "عَمَّ تَسْأَلُ يَا أَخِي؟", "kunci": "عَمَّ تَسْأَلُ يَا أَخِي؟"},
            {"no": "2", "tts": "يَنْبَغِي أَلَّا تُهْمِلَ مُرَاجَعَةَ الْقَوَاعِدِ.", "kunci": "يَنْبَغِي أَلَّا تُهْمِلَ مُرَاجَعَةَ الْقَوَاعِدِ."},
            {"no": "3", "tts": "إِلَّا تَحْضُرِ الْجَلْسَةَ فَلَنْ تَسْتَفِيدَ.", "kunci": "إِلَّا تَحْضُرِ الْجَلْسَةَ فَلَنْ تَسْتَفِيدَ."},
            {"no": "4", "tts": "اجْتَمَعَ الْقَوْمُ حِينَئِذٍ بَدَأَ اللِّقَاءُ.", "kunci": "اجْتَمَعَ الْقَوْمُ حِينَئِذٍ بَدَأَ اللِّقَاءُ."},
            {"no": "5", "tts": "قَرَأْتُ ثُلْثَ مِائَةٍ صَفْحَةٍ.", "kunci": "قَرَأْتُ ثُلْثَ مِائَةٍ صَفْحَةٍ."},
        ],
        "catatan_penilaian": "Nilai ketepatan 5 kalimat istimai fokus الوصل والفصل (5 poin).",
    },
    "المستوى ٣ — المتقدم (٢٠ درجة)": {
        "kode": "lvl3",
        "bobot": 20,
        "items": [
            {
                "no": "1",
                "tts": "فِي الْكِتَابَةِ الْيَوْمِيَّةِ، لَا يَكْفِي أَنْ يَعْرِفَ الْكَاتِبُ مَعْنَى الْجُمْلَةِ فَحَسْبُ، بَلْ يَحْتَاجُ إِلَى ضَبْطِ رَسْمِهَا حَتَّى لَا يَلْتَبِسَ الْمَعْنَى عَلَى الْقَارِئِ.",
                "kunci": "فِي الْكِتَابَةِ الْيَوْمِيَّةِ، لَا يَكْفِي أَنْ يَعْرِفَ الْكَاتِبُ مَعْنَى الْجُمْلَةِ فَحَسْبُ، بَلْ يَحْتَاجُ إِلَى ضَبْطِ رَسْمِهَا حَتَّى لَا يَلْتَبِسَ الْمَعْنَى عَلَى الْقَارِئِ.",
            },
            {
                "no": "2",
                "tts": "فَإِذَا سَأَلْتَ زَمِيلَكَ: عَمَّ تَبْحَثُ؟ فَذَلِكَ يَخْتَلِفُ عَنْ قَوْلِكَ: سَأُخْبِرُكَ عَمَّا دَارَ فِي الِاجْتِمَاعِ.",
                "kunci": "فَإِذَا سَأَلْتَ زَمِيلَكَ: عَمَّ تَبْحَثُ؟ فَذَلِكَ يَخْتَلِفُ عَنْ قَوْلِكَ: سَأُخْبِرُكَ عَمَّا دَارَ فِي الِاجْتِمَاعِ.",
            },
            {
                "no": "3",
                "tts": "وَكَذَلِكَ فِي التَّوْجِيهِ؛ إِذْ يَنْبَغِي أَلَّا نَتَهَاوَنَ فِي مُرَاجَعَةِ النُّصُوصِ قَبْلَ نَشْرِهَا، وَأَنْ نُنَبِّهَ الْمُتَعَلِّمَ أَنْ لَا يَغْفُلَ عَنْ أَصْلِ الْكَلِمَةِ، وَحَبَّذَا لَوِ الْتَزَمَ الْجَمِيعُ بِالْوُضُوحِ.",
                "kunci": "وَكَذَلِكَ فِي التَّوْجِيهِ؛ إِذْ يَنْبَغِي أَلَّا نَتَهَاوَنَ فِي مُرَاجَعَةِ النُّصُوصِ قَبْلَ نَشْرِهَا، وَأَنْ نُنَبِّهَ الْمُتَعَلِّمَ أَنْ لَا يَغْفُلَ عَنْ أَصْلِ الْكَلِمَةِ، وَحَبَّذَا لَوِ الْتَزَمَ الْجَمِيعُ بِالْوُضُوحِ.",
            },
            {
                "no": "4",
                "tts": "وَإِلَّا تَرَاجَعَ مُسْتَوَى الدِّقَّةِ فِي الْمُرَاسَلَاتِ، فَحِينَئِذٍ يَقْرَأُ النَّاسُ ثُلْثَ مِائَةٍ صَفْحَةٍ أَوْ أَكْثَرَ دُونَ أَنْ يَطْمَئِنُّوا إِلَى سَلَامَةِ الصِّيَاغَةِ.",
                "kunci": "وَإِلَّا تَرَاجَعَ مُسْتَوَى الدِّقَّةِ فِي الْمُرَاسَلَاتِ، فَحِينَئِذٍ يَقْرَأُ النَّاسُ ثُلْثَ مِائَةٍ صَفْحَةٍ أَوْ أَكْثَرَ دُونَ أَنْ يَطْمَئِنُّوا إِلَى سَلَامَةِ الصِّيَاغَةِ.",
            },
        ],
        "catatan_penilaian": (
            "Fokus ketepatan الوصل والفصل pada: عَمَّ، عَمَّا، أَلَّا، أَنْ لَا، حَبَّذَا، إِلَّا، فَحِينَئِذٍ، ثُلْثَ مِائَةٍ."
        ),
    },
}


# ==========================================
# FUNGSI BANTUAN & TTS
# ==========================================
def get_secret(key: str, default: str = "") -> str:
    try:
        val = st.secrets[key]
        return "" if val is None else str(val)
    except Exception:
        return os.environ.get(key, default)


def _rate_to_edge_str(speed: float) -> str:
    pct = int(round((speed - 1.0) * 100))
    return f"{pct:+d}%"


async def _synth_edge_tts(text: str, out_path: str, voice: str, rate_str: str) -> None:
    import edge_tts

    communicate = edge_tts.Communicate(text=text, voice=voice, rate=rate_str)
    await communicate.save(out_path)


def buat_audio_tts(text: str, speed: float = 1.0, voice: str = "ar-SA-ZariyahNeural") -> tuple[bytes | None, str]:
    key = hashlib.sha256(f"{voice}|{speed:.2f}|{text}".encode("utf-8")).hexdigest()[:16]
    cache_file = os.path.join(AUDIO_CACHE_DIR, f"{key}.mp3")
    if os.path.exists(cache_file) and os.path.getsize(cache_file) > 0:
        with open(cache_file, "rb") as f:
            return f.read(), "cache"

    try:
        rate_str = _rate_to_edge_str(speed)
        asyncio.run(_synth_edge_tts(text, cache_file, voice, rate_str))
        with open(cache_file, "rb") as f:
            return f.read(), "edge-tts"
    except Exception:
        try:
            from gtts import gTTS

            slow = speed < 0.9
            tts = gTTS(text=re.sub(r"\s+", " ", text).strip(), lang="ar", slow=slow)
            tts.save(cache_file)
            with open(cache_file, "rb") as f:
                return f.read(), "gTTS"
        except Exception as e:
            return None, f"Audio gagal: {e}"


def nilai_istimai(mustawa: str, soal: dict, jawaban: str) -> dict:
    api_key = get_secret("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("GEMINI_API_KEY belum diatur di Secrets.")

    client = genai.Client(api_key=api_key)
    bobot = soal["bobot"]
    kunci_gabung = "\n".join(f"{it['no']}. {it['kunci']}" for it in soal["items"])

    prompt = f"""
Nilai latihan *Imla' Istima'i* mahasiswa pada BAB 4: الوصل والفصل ({mustawa}).
Skala nilai: 0 sampai {bobot}.
Catatan khusus: {soal["catatan_penilaian"]}

TEKS / KUNCI ACUAN:
{kunci_gabung}

JAWABAN MAHASISWA:
{jawaban}

Balas HANYA JSON valid:
{{
  "nilai_mentah": 0,
  "persen": 0,
  "ringkasan": "ringkasan singkat bahasa Indonesia",
  "koreksi": [
    {{"ditulis": "...", "seharusnya": "...", "alasan": "..."}}
  ]
}}
"""
    preferred = get_secret("GEMINI_MODEL", "models/gemini-3.5-flash-lite").strip()
    candidates = [
        preferred,
        "models/gemini-3.5-flash-lite",
        "models/gemini-3.8-flash",
    ]
    seen = set()
    last_err = None

    for model_name in candidates:
        if not model_name or model_name in seen:
            continue
        seen.add(model_name)
        try:
            res = client.models.generate_content(
                model=model_name,
                contents=prompt,
                config=types.GenerateContentConfig(response_mime_type="application/json", temperature=0.2),
            )
            return json.loads(res.text)
        except Exception as e:
            last_err = e
            msg = str(e)
            if "404" in msg or "NOT_FOUND" in msg:
                continue
            raise

    raise last_err if last_err else RuntimeError("Tidak ada model Gemini yang tersedia.")


def simpan_gsheet(payload: dict) -> tuple[bool, str]:
    url = get_secret("GSHEET_WEBHOOK_URL")
    token = get_secret("GSHEET_TOKEN")
    if not url:
        return False, "GSHEET_WEBHOOK_URL belum diatur."
    try:
        r = requests.post(url, json={**payload, "token": token}, timeout=15)
        return (True, "Tersimpan ke Google Sheets.") if r.status_code == 200 else (False, f"HTTP {r.status_code}")
    except Exception as e:
        return False, f"Error: {e}"


def muat_gsheet() -> tuple[bool, pd.DataFrame | str]:
    url = get_secret("GSHEET_WEBHOOK_URL")
    token = get_secret("GSHEET_TOKEN")
    if not url:
        return False, "GSHEET_WEBHOOK_URL belum diatur."
    try:
        r = requests.get(url, params={"token": token}, timeout=15)
        if r.status_code != 200:
            return False, f"HTTP {r.status_code}"
        data = r.json()
        if not data.get("ok"):
            return False, data.get("error", "Respons tidak valid.")
        rows = data.get("rows", [])
        return True, pd.DataFrame(rows) if rows else pd.DataFrame()
    except Exception as e:
        return False, f"Error: {e}"


# ==========================================
# ANTARMUKA UTAMA
# ==========================================
st.markdown(
    """
    <div class="hero-card">
      <div style="font-size:1.75rem;font-weight:700;color:#18332c;direction:rtl;text-align:right;">خَرِيطَةُ الْإِمْلَاءِ</div>
      <div style="font-size:1.05rem;color:#3d6b5e;margin-top:4px;">الباب الرابع: الوصل والفصل — الإملاء الاستماعي (Total ٣٥ درجة)</div>
    </div>
    """,
    unsafe_allow_html=True,
)

tab_latihan, tab_admin = st.tabs(["🎧 Latihan Istima'i", "🔐 Admin"])

with tab_latihan:
    st.markdown(
        '<div class="hint-bar"><strong>Petunjuk:</strong> Putar audio per nomor, atur kecepatan bila perlu, lalu tulis di kolom jawaban tanpa <em>autocorrect</em>. Tidak perlu mengisi nama atau NIM.</div>',
        unsafe_allow_html=True,
    )

    c_lvl, c_spd, c_voice = st.columns([2, 1, 1.3])
    with c_lvl:
        mustawa = st.selectbox("Pilih Mustawa:", list(SOAL_ISTIMAI.keys()))
    with c_spd:
        speed = st.selectbox("Kecepatan:", [0.75, 0.85, 1.0, 1.15], index=1)
    with c_voice:
        voice = st.selectbox("Suara:", ["ar-SA-ZariyahNeural", "ar-EG-SalmaNeural", "ar-SA-HamedNeural"])

    soal = SOAL_ISTIMAI[mustawa]

    st.markdown("#### Pemutar Audio per Nomor")
    for it in soal["items"]:
        with st.container(border=True):
            col_no, col_btn = st.columns([3, 1])
            with col_no:
                st.markdown(f"**Nomor {it['no']}** — Dengarkan lalu tulis di bawah.")
            with col_btn:
                play_clicked = st.button(f"▶️ Putar #{it['no']}", key=f"play_{soal['kode']}_{it['no']}", use_container_width=True)

            audio_key = f"audio_{soal['kode']}_{it['no']}_{voice}_{speed}"
            if play_clicked:
                with st.spinner("Menyiapkan audio..."):
                    data_mp3, src = buat_audio_tts(it["tts"], speed=float(speed), voice=voice)
                    st.session_state[audio_key] = (data_mp3, src)

            if audio_key in st.session_state:
                data_mp3, src = st.session_state[audio_key]
                if data_mp3:
                    st.audio(data_mp3, format="audio/mp3")
                else:
                    st.warning(src)

    with st.form("form_istimai_bab4"):
        jawaban = st.text_area("اكتب ما سمعته هنا / Jawaban Istima'i:", height=200, placeholder="١. ...\n٢. ...")
        kirim = st.form_submit_button("✅ Kirim & Nilai Latihan", type="primary", use_container_width=True)

    if kirim:
        if not jawaban.strip():
            st.warning("Jawaban tidak boleh kosong.")
        else:
            with st.spinner("Menilai imla istima'i..."):
                try:
                    hasil = nilai_istimai(mustawa, soal, jawaban.strip())
                    bobot = soal["bobot"]
                    mentah = float(hasil.get("nilai_mentah", 0))
                    persen = float(hasil.get("persen", (mentah / bobot) * 100 if bobot else 0))

                    st.success(f"Nilai: **{mentah:.1f} / {bobot}** (**{persen:.1f}%**)")
                    st.write(hasil.get("ringkasan", ""))

                    for item in hasil.get("koreksi", []):
                        st.markdown(
                            f"- `{item.get('ditulis', '-')}` → **`{item.get('seharusnya', '-')}`** — _{item.get('alasan', '')}_"
                        )

                    kunci_teks = "\n".join(f"{it['no']}. {it['kunci']}" for it in soal["items"])
                    with st.expander("📖 Kunci Jawaban"):
                        st.markdown(f'<div class="rtl-box" style="white-space:pre-line;">{kunci_teks}</div>', unsafe_allow_html=True)

                    ok, msg = simpan_gsheet(
                        {
                            "jenis": "Imla Istimai - Bab 4 (Al-Washl wa al-Fashl)",
                            "mustawa": mustawa,
                            "skor": round(persen, 1),
                            "jawaban": jawaban.strip(),
                            "ringkasan": f"{mentah:.1f}/{bobot} | {hasil.get('ringkasan', '')}",
                        }
                    )
                    st.caption(f"{'📁' if ok else 'ℹ️'} {msg}")
                except Exception as e:
                    st.error(f"Gagal menilai: {e}")

with tab_admin:
    st.markdown("### Rekap Nilai Istima'i (Bab 4)")
    expected_pass = get_secret("ADMIN_PASSWORD", get_secret("GSHEET_TOKEN", "kharitah-imla-istimai-4"))
    pwd = st.text_input("Password Admin:", type="password")

    if pwd == expected_pass:
        if st.button("🔄 Refresh Data"):
            st.session_state.pop("df_istimai_bab4", None)

        if "df_istimai_bab4" not in st.session_state:
            ok, res = muat_gsheet()
            if ok:
                st.session_state.df_istimai_bab4 = res
            else:
                st.session_state.df_istimai_bab4 = None
                st.error(res)

        df = st.session_state.get("df_istimai_bab4")
        if isinstance(df, pd.DataFrame) and not df.empty:
            view = df.copy()
            skor_col = "Skor" if "Skor" in view.columns else ("skor" if "skor" in view.columns else None)
            if skor_col:
                view["Skor"] = pd.to_numeric(view[skor_col], errors="coerce").fillna(0)
            else:
                view["Skor"] = 0.0

            benar_pct = view["Skor"].mean()
            salah_pct = max(0.0, 100.0 - benar_pct)

            k1, k2, k3 = st.columns(3)
            k1.metric("Total Masuk", len(view))
            k2.metric("Rata-rata Benar", f"{benar_pct:.1f}%")
            k3.metric("Rata-rata Salah", f"{salah_pct:.1f}%")

            st.dataframe(view, use_container_width=True)
            st.download_button(
                "📥 Download CSV",
                data=view.to_csv(index=False).encode("utf-8-sig"),
                file_name="kharitah-imla-istimai-4.csv",
                mime="text/csv",
                use_container_width=True,
            )
        elif isinstance(df, pd.DataFrame):
            st.info("Belum ada data masuk.")
    elif pwd:
        st.error("Password salah.")
