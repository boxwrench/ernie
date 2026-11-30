#!/usr/bin/env python3
"""AA-LCR v1.1 runner for an OpenAI-compatible server (reproduces the author's ERNIE-5.5 HTR setup).

  python3 bench/aa_lcr/run_aa_lcr.py --label ernie55-htr-v2 [--limit N] [--base http://127.0.0.1:8000/v1]

Prompt: the official template from the AA-LCR README (documents in data_source_filenames order, then the question).
Sampling: the model's defaults as the author ran them: temperature 1.0, top_p 0.95, top_k 40, reasoning effort left
unset (ERNIE's encoder defaults to "high"). One request at a time (c1). Questions are sent grouped by document set so
the server's prefix cache can reuse identical document prefixes; this does not change any prompt.
Resumable: one JSON per question in data/aa-lcr/runs/<label>/, existing ones are skipped. Grading is a separate step
(judge.py) so answers can be judged blind.
"""
import argparse, csv, json, os, sys, time, unicodedata, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
DATA = os.path.join(ROOT, 'data', 'aa-lcr', 'dataset')

TEMPLATE = """BEGIN INPUT DOCUMENTS

{documents_text}

END INPUT DOCUMENTS

Answer the following question using the input documents provided above.

START QUESTION

{question}

END QUESTION
"""

def load_questions():
    rows = list(csv.DictReader(open(os.path.join(DATA, 'AA-LCR_Dataset.csv'), encoding='utf-8')))
    for r in rows:
        r['data_source_filenames'] = r['data_source_filenames'].split(';')
        r['answer'] = r['answer'].split(';')
    return rows

def resolve(base, name):
    # the CSV and the extracted archive can differ in Unicode normalisation (e.g. NFC 'ş' vs NFD 's'+cedilla)
    for cand in (name, unicodedata.normalize('NFC', name), unicodedata.normalize('NFD', name)):
        if os.path.exists(os.path.join(base, cand)): return os.path.join(base, cand)
    want = unicodedata.normalize('NFC', name)
    for f in os.listdir(base):
        if unicodedata.normalize('NFC', f) == want: return os.path.join(base, f)
    raise FileNotFoundError(os.path.join(base, name))

def build_prompt(r):
    base = os.path.join(DATA, 'docs', 'lcr', r['document_category'], r['document_set_id'])
    docs = [open(resolve(base, f), encoding='utf-8').read() for f in r['data_source_filenames']]
    documents_text = "\n\n".join(f"BEGIN DOCUMENT {i + 1}:\n{d}\nEND DOCUMENT {i + 1}" for i, d in enumerate(docs))
    return TEMPLATE.format(documents_text=documents_text, question=r['question'])

def ask(base, model, prompt, max_tokens):
    body = {'model': model, 'messages': [{'role': 'user', 'content': prompt}], 'max_tokens': max_tokens,
            'temperature': 1.0, 'top_p': 0.95, 'top_k': 40}
    req = urllib.request.Request(f'{base}/chat/completions', data=json.dumps(body).encode(),
                                 headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=7200) as resp:
        return json.load(resp)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--label', required=True); ap.add_argument('--base', default='http://127.0.0.1:8000/v1')
    ap.add_argument('--model', default='ernie-5.5'); ap.add_argument('--max-tokens', type=int, default=65536)
    ap.add_argument('--limit', type=int, default=0)
    a = ap.parse_args()
    out = os.path.join(ROOT, 'data', 'aa-lcr', 'runs', a.label); os.makedirs(out, exist_ok=True)
    qs = sorted(load_questions(), key=lambda r: (r['document_category'], r['document_set_id'], int(r['question_id'])))
    if a.limit: qs = qs[:a.limit]
    done = 0
    for r in qs:
        f = os.path.join(out, f"q{int(r['question_id']):03d}.json")
        if os.path.exists(f): done += 1; continue
        prompt = build_prompt(r); t0 = time.time()
        try:
            res = ask(a.base, a.model, prompt, a.max_tokens); err = None
        except Exception as e:
            res, err = None, repr(e)
        dt = time.time() - t0
        msg = (res or {}).get('choices', [{}])[0].get('message', {}) if res else {}
        rec = {'question_id': int(r['question_id']), 'category': r['document_category'], 'set': r['document_set_id'],
               'question': r['question'], 'official_answer': r['answer'], 'csv_input_tokens': int(r['input_tokens']),
               'answer': msg.get('content'), 'reasoning_chars': len(msg.get('reasoning_content') or msg.get('reasoning') or ''),
               'finish_reason': (res or {}).get('choices', [{}])[0].get('finish_reason') if res else None,
               'usage': (res or {}).get('usage'), 'wall_s': round(dt, 1), 'error': err}
        if err is None:  # write only completed requests so a crash or restart retries the question
            json.dump(rec, open(f, 'w'), indent=1)
        done += 1
        u = rec['usage'] or {}
        print(f"[{done}/{len(qs)}] q{rec['question_id']:03d} {rec['category']}/{rec['set']} {dt:6.0f}s "
              f"prompt={u.get('prompt_tokens')} cached={(u.get('prompt_tokens_details') or {}).get('cached_tokens')} "
              f"out={u.get('completion_tokens')} finish={rec['finish_reason']} err={err}", flush=True)

if __name__ == '__main__':
    main()
