#!/usr/bin/env python
"""Translator with Tone — translate text into any language with real control over
formality and voice. Auto-detects the source language; adapts idioms naturally instead
of translating word-for-word; explains the tone choices it made.

Reliability: ONE Claude call with forced tool-use returns schema-valid JSON
(detected_language + translation + tone_notes). Ollama fallback uses constrained JSON.

  pip install flask requests anthropic
  python app.py            # http://127.0.0.1:7860

Project #8 of the "30 Projects in 15 Days" challenge — GritAI.
"""
import os, json
from flask import Flask, request, jsonify, Response

PORT = int(os.environ.get("PORT", "7860"))
ANTHROPIC_KEY = os.environ.get("ANTHROPIC_API_KEY")
ANTHROPIC_MODEL = os.environ.get("ANTHROPIC_MODEL", "claude-haiku-4-5")
OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434")
OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "qwen2.5:7b")

LANGUAGES = ["Spanish", "French", "German", "Italian", "Portuguese", "Dutch", "Japanese",
             "Korean", "Chinese (Simplified)", "Chinese (Traditional)", "Arabic", "Hindi",
             "Russian", "Polish", "Turkish", "Vietnamese", "Thai", "Greek", "Hebrew", "Swedish"]
FORMALITIES = ["Formal", "Neutral", "Casual"]
VOICES = ["Professional", "Warm", "Playful", "Direct"]
MAX_CHARS = 5000

TRANSLATE_TOOL = {
    "name": "translate",
    "description": "Return the translation with detected source language and a note on tone choices.",
    "input_schema": {
        "type": "object",
        "properties": {
            "detected_language": {"type": "string", "description": "The source language you detected."},
            "translation": {"type": "string", "description": "The translated text in the target language."},
            "tone_notes": {"type": "string",
                           "description": "One short sentence on how you rendered the formality/voice "
                                          "(e.g. word choices, register, idioms adapted)."},
        },
        "required": ["detected_language", "translation", "tone_notes"],
    },
}


def translate(text, target, formality, voice):
    sysp = (
        f"You are an expert translator. Translate the user's text into {target}. "
        f"Register: {formality.lower()}. Voice: {voice.lower()}. "
        "Translate for MEANING, not word-for-word — adapt idioms, politeness levels, and phrasing so it "
        f"reads naturally to a native {target} speaker in that register. Preserve names, numbers, and "
        "formatting. Detect the source language. Return the translation, the detected source language, "
        "and one short sentence noting the tone choices you made. Never add content that isn't in the source."
    )
    if ANTHROPIC_KEY:
        import anthropic
        client = anthropic.Anthropic(api_key=ANTHROPIC_KEY)
        r = client.messages.create(
            model=ANTHROPIC_MODEL, max_tokens=2048, system=sysp,
            tools=[TRANSLATE_TOOL], tool_choice={"type": "tool", "name": "translate"},
            messages=[{"role": "user", "content": text}])
        for b in r.content:
            if b.type == "tool_use":
                return b.input
        return {"detected_language": "?", "translation": "", "tone_notes": ""}
    import requests
    r = requests.post(f"{OLLAMA_URL}/api/chat", timeout=180, json={
        "model": OLLAMA_MODEL, "stream": False, "format": TRANSLATE_TOOL["input_schema"],
        "messages": [{"role": "system", "content": sysp}, {"role": "user", "content": text}],
        "options": {"temperature": 0.2}})
    r.raise_for_status()
    return json.loads(r.json()["message"]["content"])


app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 2 * 1024 * 1024


@app.route("/")
def home():
    return Response(PAGE, mimetype="text/html")


@app.route("/api/translate", methods=["POST"])
def api_translate():
    b = request.get_json(force=True)
    text = (b.get("text") or "").strip()[:MAX_CHARS]
    target = (b.get("target") or "Spanish").strip()
    formality = (b.get("formality") or "Neutral").strip()
    voice = (b.get("voice") or "Professional").strip()
    if not text:
        return jsonify(error="Enter some text to translate."), 400
    if target not in LANGUAGES:
        target = target[:40] or "Spanish"
    if formality not in FORMALITIES:
        formality = "Neutral"
    if voice not in VOICES:
        voice = "Professional"
    try:
        out = translate(text, target, formality, voice)
    except Exception as e:
        import sys; print("translate error:", repr(e), file=sys.stderr, flush=True)
        return jsonify(error="Translation failed — please try again."), 200
    return jsonify(translation=out.get("translation", ""),
                   detected=out.get("detected_language", "?"),
                   notes=out.get("tone_notes", ""), target=target,
                   formality=formality, voice=voice)


PAGE = """<!doctype html><html lang="en"><head><meta charset="utf-8">
<title>Translator with Tone</title>
<meta name="viewport" content="width=device-width,initial-scale=1">
<style>
:root{--primary:#0d9488;--accent:#14b8a6;--ink:#0f1e1c;--bg:#eefbf8;--card:#fff;--muted:#5b7c77;--line:#d7ece8}
*{box-sizing:border-box}html,body{height:100%}
body{margin:0;font-family:'Segoe UI',system-ui,-apple-system,sans-serif;color:var(--ink);
 background:radial-gradient(140% 90% at 50% 0%,#fff,var(--bg) 60%);display:flex;justify-content:center}
.app{width:100%;max-width:880px;min-height:100dvh;display:flex;flex-direction:column;padding:0 16px}
header{padding:26px 4px 12px;display:flex;align-items:center;gap:13px}
.hic{width:46px;height:46px;border-radius:13px;display:grid;place-items:center;font-size:23px;flex:none;color:#fff;
 background:linear-gradient(135deg,var(--primary),var(--accent));box-shadow:0 10px 26px -10px rgba(13,148,136,.6)}
header h1{margin:0;font-size:23px;font-weight:800;letter-spacing:-.4px}
header p{margin:2px 0 0;color:var(--muted);font-size:13.5px}
.card{background:var(--card);border:1px solid var(--line);border-radius:16px;padding:16px;box-shadow:0 6px 22px rgba(15,30,28,.05)}
textarea{width:100%;min-height:150px;border:0;outline:none;resize:vertical;font-size:15px;line-height:1.55;color:var(--ink);font-family:inherit;background:transparent}
.controls{display:flex;flex-wrap:wrap;gap:12px;align-items:flex-end;margin-top:12px}
.ctl{display:flex;flex-direction:column;gap:5px}
.ctl label{font-size:11px;text-transform:uppercase;letter-spacing:.5px;color:var(--muted);font-weight:600}
select{padding:10px 12px;border:1px solid var(--line);border-radius:11px;font-size:13.5px;outline:none;background:#f7fdfc;color:var(--ink);font-family:inherit;cursor:pointer}
select:focus{border-color:var(--accent)}
.go{margin-left:auto;border:0;border-radius:12px;padding:12px 26px;font-size:15px;font-weight:600;cursor:pointer;color:#fff;background:linear-gradient(135deg,var(--primary),var(--accent));transition:.15s}
.go:hover{filter:brightness(1.07)}.go:disabled{opacity:.5;cursor:default}
.tools{display:flex;gap:10px;align-items:center;margin-top:10px}
.chip{display:inline-flex;align-items:center;gap:7px;background:var(--card);border:1px solid var(--line);border-radius:20px;padding:7px 13px;font-size:12.5px;cursor:pointer;transition:.15s}
.chip:hover{border-color:var(--accent);color:var(--accent)}
.out{margin:18px 0;display:none}.out.show{display:block}
.meta{display:flex;flex-wrap:wrap;gap:8px;margin-bottom:10px;font-size:12px}
.tag{background:#e2f5f1;color:var(--primary);border-radius:20px;padding:4px 11px;font-weight:600}
.result{font-size:16px;line-height:1.6;white-space:pre-wrap;color:var(--ink)}
.notes{margin-top:12px;font-size:13px;color:var(--muted);font-style:italic;border-top:1px solid var(--line);padding-top:10px}
.rowact{display:flex;justify-content:space-between;align-items:center;margin:2px 2px 12px}
.rowact h2{margin:0;font-size:12px;color:var(--muted);text-transform:uppercase;letter-spacing:.5px}
.cp{border:1px solid var(--line);background:#fff;border-radius:9px;padding:7px 13px;font-size:12.5px;cursor:pointer;color:var(--primary)}
.cp:hover{border-color:var(--accent)}
.spin{display:inline-flex;gap:6px;padding:16px 2px}.spin span{width:9px;height:9px;border-radius:50%;background:var(--accent);opacity:.5;animation:bd 1.2s infinite}
.spin span:nth-child(2){animation-delay:.2s}.spin span:nth-child(3){animation-delay:.4s}
@keyframes bd{0%,60%,100%{transform:translateY(0);opacity:.35}30%{transform:translateY(-6px);opacity:1}}
.foot{text-align:center;font-size:10.5px;color:var(--muted);padding:16px 0 22px}.foot b{color:#3f5c57}
</style></head>
<body><div class="app">
<header><div class="hic">🌐</div><div><h1>Translator with Tone</h1>
 <p>Translate into any language — with control over formality and voice. Not word-for-word.</p></div></header>
<div class="card">
 <textarea id="src" placeholder="Type or paste text in any language…"></textarea>
 <div class="controls">
  <div class="ctl"><label>Into</label><select id="target"></select></div>
  <div class="ctl"><label>Formality</label><select id="formality"></select></div>
  <div class="ctl"><label>Voice</label><select id="voice"></select></div>
  <button class="go" id="go" onclick="run()">Translate →</button>
 </div>
 <div class="tools"><span class="chip" onclick="loadSample()">✨ Load sample</span></div>
</div>
<div class="out" id="out">
 <div class="rowact"><h2>Translation</h2><button class="cp" id="cp" onclick="copyOut()">⧉ Copy</button></div>
 <div class="card">
  <div class="meta" id="meta"></div>
  <div class="result" id="result"></div>
  <div class="notes" id="notes"></div>
 </div>
</div>
<div class="foot">One schema-valid AI call · translates for meaning, not word-for-word · <b>GritAI</b></div>
</div><script>
const LANGS=%LANGS%,FORMS=%FORMS%,VOICES=%VOICES%;
const $=id=>document.getElementById(id);
const src=$('src'),go=$('go'),out=$('out');
function fill(sel,arr,def){sel.innerHTML=arr.map(v=>'<option'+(v===def?' selected':'')+'>'+v+'</option>').join('');}
fill($('target'),LANGS,'Spanish');fill($('formality'),FORMS,'Neutral');fill($('voice'),VOICES,'Professional');
function esc(s){return String(s==null?'':s).replace(/[&<>]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;'}[c]));}
function loadSample(){src.value="Hey, just wanted to check in — are we still good for the meeting tomorrow? Let me know if anything changes!";run();}
function copyOut(){const t=$('result').textContent;navigator.clipboard.writeText(t);$('cp').textContent='✓ Copied';setTimeout(()=>$('cp').textContent='⧉ Copy',1400);}
function run(){if(go.disabled)return;const text=src.value.trim();if(!text){src.focus();return;}
 go.disabled=true;go.textContent='Translating…';out.classList.add('show');
 $('meta').innerHTML='';$('notes').innerHTML='';
 $('result').innerHTML='<span class="spin"><span></span><span></span><span></span></span>';
 fetch('/api/translate',{method:'POST',headers:{'Content-Type':'application/json'},
   body:JSON.stringify({text:text,target:$('target').value,formality:$('formality').value,voice:$('voice').value})})
 .then(r=>r.json()).then(d=>{
  if(d.error){$('result').textContent=d.error;return;}
  $('meta').innerHTML='<span class="tag">'+esc(d.detected)+' → '+esc(d.target)+'</span>'+
    '<span class="tag">'+esc(d.formality)+'</span><span class="tag">'+esc(d.voice)+'</span>';
  $('result').textContent=d.translation;
  $('notes').textContent=d.notes?('Tone: '+d.notes):'';
 }).catch(()=>{$('result').textContent='Something went wrong — please try again.';})
 .finally(()=>{go.disabled=false;go.textContent='Translate →';});
}
src.addEventListener('keydown',e=>{if((e.ctrlKey||e.metaKey)&&e.key==='Enter')run();});
</script></body></html>""".replace("%LANGS%", json.dumps(LANGUAGES)).replace("%FORMS%", json.dumps(FORMALITIES)).replace("%VOICES%", json.dumps(VOICES))


if __name__ == "__main__":
    backend = "Claude API" if ANTHROPIC_KEY else f"Ollama ({OLLAMA_MODEL} @ {OLLAMA_URL})"
    print(f"Translator with Tone on http://127.0.0.1:{PORT}  [backend: {backend}]", flush=True)
    app.run(host="0.0.0.0", port=PORT, threaded=True)
