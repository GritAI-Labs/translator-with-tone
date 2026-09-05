---
title: Translator with Tone
emoji: 🌐
colorFrom: green
colorTo: blue
sdk: docker
app_port: 7860
pinned: false
short_description: Translate with formality & voice control · 30-in-15 #8
---

# Translator with Tone 🌐

Translate text into any language with real control over **how it sounds** — pick a **formality**
(Formal / Neutral / Casual) and a **voice** (Professional / Warm / Playful / Direct). It auto-detects
the source language, translates for **meaning** (adapting idioms and politeness, not word-for-word),
and tells you the tone choices it made.

> Project **#8** of my *"30 AI Projects in 15 Days"* build-in-public challenge.

**▶ Live demo: https://translate.gritai.solutions**

![demo](demo.png)

## Why it's different
Most translators give you one flat register. The same sentence should sound different in a legal
email vs. a text to a friend — this one lets you dial that in, and adapts idioms so it reads
naturally to a native speaker instead of stiff and literal.

## How it works
- **One Claude call** with **forced tool-use** → schema-valid `{detected_language, translation,
  tone_notes}` every time (Ollama fallback uses constrained JSON decoding).
- The system prompt encodes the target language + formality + voice, and instructs translate-for-
  meaning with idiom adaptation.

## Run locally
```bash
pip install -r requirements.txt
export ANTHROPIC_API_KEY=sk-ant-...      # or set OLLAMA_URL / OLLAMA_MODEL
python app.py                            # http://127.0.0.1:7860
```

## Deploy (always-on)
Ships with a `Dockerfile` — works on **Hugging Face Spaces**, Render, Railway, or Fly.io.
Set `ANTHROPIC_API_KEY` (+ optional `ANTHROPIC_MODEL`) as a secret.

---
Built by **Robert Lucyk** · [GritAI Solutions](https://gritai.solutions) · part of the 30-in-15 challenge.
