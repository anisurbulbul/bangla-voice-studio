from flask import Flask, request, jsonify, send_file, render_template_string
import asyncio, edge_tts, uuid, re
from pathlib import Path

app = Flask(__name__)
OUT = Path(__file__).parent / "audio"
OUT.mkdir(exist_ok=True)

VOICES = {
    "nabanita": "bn-BD-NabanitaNeural",
    "pradeep": "bn-BD-PradeepNeural",
    "tanishaa": "bn-IN-TanishaaNeural",
    "bashkar": "bn-IN-BashkarNeural"
}
RATES = {"-20%", "-10%", "+0%", "+10%", "+20%"}

HTML = """<!doctype html><html lang='bn'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>
<title>বাংলা AI Voice Studio</title><style>
*{box-sizing:border-box}body{margin:0;background:#f2f5fa;color:#172033;font-family:system-ui,'Noto Sans Bengali','Segoe UI',sans-serif}
main{max-width:850px;margin:32px auto;padding:16px}.card{background:#fff;border:1px solid #dce3ed;border-radius:18px;padding:24px;box-shadow:0 8px 28px #182b4610}
h1{margin:0 0 6px;font-size:27px}.muted{color:#667085}.label{display:block;font-weight:650;margin:17px 0 8px}
textarea,select{width:100%;border:1px solid #cfd8e5;border-radius:11px;padding:12px;font:inherit}
textarea{min-height:260px;line-height:1.75;resize:vertical}.grid{display:grid;grid-template-columns:1fr 1fr;gap:16px}
.actions{display:flex;gap:10px;flex-wrap:wrap;margin-top:18px}button,a{border:0;border-radius:10px;padding:12px 18px;background:#2457d6;color:white;font:inherit;font-weight:650;text-decoration:none;cursor:pointer}
.secondary{background:#e9eef8;color:#23365e}button:disabled{opacity:.55;cursor:wait}
.status{margin-top:14px;min-height:25px}.progress{height:8px;background:#e7ecf4;border-radius:9px;overflow:hidden;margin-top:8px;display:none}.bar{height:100%;width:0;background:#2457d6;transition:width .2s}
.result{display:none;margin-top:18px;padding:16px;background:#f6f8fc;border-radius:12px}audio{width:100%;margin:12px 0}.small{font-size:13px;color:#667085;margin-top:16px}
@media(max-width:600px){.grid{grid-template-columns:1fr}.card{padding:18px}h1{font-size:23px}}
</style></head><body><main><section class='card'>
<h1>বাংলা AI Voice Studio</h1><p class='muted'>দীর্ঘ বাংলা লেখা থেকে একটিমাত্র MP3 তৈরি করুন।</p>
<label class='label' for='txt'>আপনার বাংলা লেখা</label><textarea id='txt' placeholder='এখানে প্রতিবেদন, গল্প বা নিবন্ধ লিখুন বা পেস্ট করুন...'></textarea>
<div class='grid'><div><label class='label' for='voice'>বাংলা কণ্ঠ</label><select id='voice'>
<option value='nabanita'>নারী কণ্ঠ · নবানীতা (বাংলাদেশ)</option>
<option value='pradeep'>পুরুষ কণ্ঠ · প্রদীপ (বাংলাদেশ)</option>
<option value='tanishaa'>নারী কণ্ঠ · তানিশা (ভারত)</option>
<option value='bashkar'>পুরুষ কণ্ঠ · ভাস্কর (ভারত)</option>
</select></div>
<div><label class='label' for='rate'>কথার গতি</label><select id='rate'><option value='-20%'>ধীর</option><option value='-10%'>কিছুটা ধীর</option><option value='+0%' selected>স্বাভাবিক</option><option value='+10%'>কিছুটা দ্রুত</option><option value='+20%'>দ্রুত</option></select></div></div>
<div class='actions'><button id='make'>একটি MP3 তৈরি করুন</button><button class='secondary' id='clear'>মুছে ফেলুন</button></div>
<div class='status' id='status' role='status'></div><div class='progress' id='progress'><div class='bar' id='bar'></div></div>
<div class='result' id='result'><b>আপনার সম্পূর্ণ অডিও তৈরি হয়েছে</b><audio id='player' controls></audio><a id='download' download='bangla-voice.mp3'>একটি MP3 ডাউনলোড করুন</a></div>
<p class='small'>দীর্ঘ লেখা স্বয়ংক্রিয়ভাবে ছোট অংশে ভাগ করে তৈরি হবে, শেষে একটি MP3 ফাইলে যুক্ত হবে। সর্বোচ্চ ৩০,০০০ অক্ষর। ইন্টারনেট সংযোগ প্রয়োজন।</p>
</section></main>
<script>
const $=id=>document.getElementById(id);
$('make').onclick=async()=>{
 const text=$('txt').value.trim();
 if(!text){$('status').textContent='আগে বাংলা লেখা লিখুন।';return}
 if(text.length>30000){$('status').textContent='একবারে সর্বোচ্চ ৩০,০০০ অক্ষর দিন।';return}
 $('make').disabled=true;$('result').style.display='none';$('progress').style.display='block';$('bar').style.width='8%';$('status').textContent='লেখা প্রস্তুত হচ্ছে...';
 try{
  const r=await fetch('/api/tts',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({text,voice:$('voice').value,rate:$('rate').value})});
  const d=await r.json();if(!r.ok)throw Error(d.error||'অডিও তৈরি হয়নি');
  $('bar').style.width='100%';$('player').src=d.url+'?v='+Date.now();$('download').href=d.url;$('result').style.display='block';$('status').textContent='সম্পূর্ণ অডিও তৈরি হয়েছে।';
 }catch(e){$('status').textContent='সমস্যা: '+e.message;$('bar').style.width='0%'}
 finally{$('make').disabled=false}
};
$('clear').onclick=()=>{$('txt').value='';$('status').textContent='';$('result').style.display='none';$('player').src='';$('progress').style.display='none';$('bar').style.width='0%'};
</script></body></html>"""

def split_text(text, limit=2500):
    # Prefer paragraph/sentence boundaries; preserve all source text.
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    chunks, current = [], ""
    for para in paragraphs:
        if len(para) <= limit:
            candidate = (current + "\n\n" + para).strip()
            if len(candidate) <= limit:
                current = candidate
            else:
                if current: chunks.append(current)
                current = para
            continue
        if current:
            chunks.append(current)
            current = ""
        sentences = re.split(r"(?<=[।!?])\s+", para)
        for sentence in sentences:
            sentence = sentence.strip()
            if not sentence: continue
            if len(sentence) > limit:
                for i in range(0, len(sentence), limit):
                    piece = sentence[i:i+limit]
                    if current: chunks.append(current)
                    current = piece
            else:
                candidate = (current + " " + sentence).strip()
                if len(candidate) <= limit:
                    current = candidate
                else:
                    if current: chunks.append(current)
                    current = sentence
    if current: chunks.append(current)
    return chunks

@app.get("/")
def home():
    return render_template_string(HTML)

@app.post("/api/tts")
def tts():
    data = request.get_json(silent=True) or {}
    text = (data.get("text") or "").strip()
    voice = data.get("voice", "nabanita")
    rate = data.get("rate", "+0%")
    if not text: return jsonify(error="লেখা খালি রাখা যাবে না।"), 400
    if len(text) > 30000: return jsonify(error="সর্বোচ্চ ৩০,০০০ অক্ষর দেওয়া যাবে।"), 400
    if voice not in VOICES: return jsonify(error="শুধু বাংলা কণ্ঠ ব্যবহার করা যাবে।"), 400
    if rate not in RATES: return jsonify(error="গতির মান সঠিক নয়।"), 400
    chunks = split_text(text)
    filename = uuid.uuid4().hex + ".mp3"
    final_path = OUT / filename
    temp_paths = []
    try:
        async def generate_all():
            for part in chunks:
                temp = OUT / (uuid.uuid4().hex + ".mp3")
                temp_paths.append(temp)
                await edge_tts.Communicate(part, VOICES[voice], rate=rate).save(str(temp))
        asyncio.run(generate_all())
        with final_path.open("wb") as out:
            for part_path in temp_paths:
                out.write(part_path.read_bytes())
        return jsonify(url="/audio/" + filename, parts=len(chunks))
    except Exception:
        app.logger.exception("TTS generation failed")
        final_path.unlink(missing_ok=True)
        return jsonify(error="অডিও তৈরি হয়নি। ইন্টারনেট সংযোগ পরীক্ষা করে আবার চেষ্টা করুন।"), 502
    finally:
        for p in temp_paths: p.unlink(missing_ok=True)

@app.get("/audio/<name>")
def audio(name):
    if Path(name).name != name or not name.endswith(".mp3"): return "Not found", 404
    path = OUT / name
    if not path.exists(): return "Not found", 404
    return send_file(path, mimetype="audio/mpeg", as_attachment=False)

if __name__ == "__main__":
    print("বাংলা AI Voice Studio: http://127.0.0.1:8765")
    app.run(host="127.0.0.1", port=8765, debug=False)
