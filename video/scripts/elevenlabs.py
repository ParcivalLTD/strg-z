#!/usr/bin/env python3
"""Generate the film's voice-over, sound effects and music with ElevenLabs.

  python3 scripts/elevenlabs.py vo      [--force]   vo/script.json -> public/vo/<scene>.mp3 + public/vo/vo.json
  python3 scripts/elevenlabs.py sfx     [--force]   SFX below      -> public/audio/el-<name>.mp3
  python3 scripts/elevenlabs.py music <seconds> [--force]          -> public/audio/el-score.mp3

Reads ELEVENLABS_API_KEY from the environment or video/.env (gitignored). Existing files are kept unless --force.
"""
import base64
import json
import os
import subprocess
import sys
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
API = 'https://api.elevenlabs.io'

SFX = {
    'key': ('single heavy mechanical keyboard key press, deep satisfying thock, close mic, dry', 0.7),
    'whoosh': ('fast clean cinematic air whoosh pass-by, short transition swoosh', 0.8),
    'pop': ('soft clean modern UI notification pop, minimal, gentle, dry', 0.5),
    'rewind': ('short tape rewind scrub, fast reverse whirr, clean, modern', 1.2),
    'confirm': ('satisfying soft confirm click with a gentle glassy chime, modern app success sound', 0.9),
    'impact': ('deep sub bass boom impact with a short dark tail, cinematic, clean', 2.2),
    'alert': ('soft two tone warning ping, calm UI alert, not harsh', 0.9),
    'riser': ('short airy cinematic riser swelling up, clean, ends abruptly', 2.0),
    'typing': ('fast quiet typing on a laptop keyboard, close and clean', 2.4),
}


def key():
    k = os.environ.get('ELEVENLABS_API_KEY')
    if k:
        return k
    with open(os.path.join(ROOT, '.env')) as f:
        for line in f:
            if line.startswith('ELEVENLABS_API_KEY='):
                return line.split('=', 1)[1].strip()
    sys.exit('ELEVENLABS_API_KEY missing')


def post(path, body, accept='application/json'):
    req = urllib.request.Request(
        API + path,
        data=json.dumps(body).encode(),
        headers={'xi-api-key': key(), 'Content-Type': 'application/json', 'Accept': accept},
    )
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            return r.read()
    except urllib.error.HTTPError as e:
        sys.exit(f'{path}: HTTP {e.code}: {e.read().decode()[:400]}')


def duration(path):
    out = subprocess.run(
        ['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', path],
        capture_output=True, text=True, env={**os.environ, 'LC_ALL': 'C'},
    ).stdout.strip()
    return float(out)


def words(alignment):
    """Character alignment -> word list with start/end seconds."""
    chars = alignment['characters']
    starts = alignment['character_start_times_seconds']
    ends = alignment['character_end_times_seconds']
    out, cur, s0 = [], '', None
    for c, s, e in zip(chars, starts, ends):
        if c.isspace():
            if cur:
                out.append({'w': cur, 'start': round(s0, 3), 'end': round(prev_e, 3)})
            cur, s0 = '', None
            continue
        if not cur:
            s0 = s
        cur += c
        prev_e = e
    if cur:
        out.append({'w': cur, 'start': round(s0, 3), 'end': round(prev_e, 3)})
    return out


def vo(force):
    spec = json.load(open(os.path.join(ROOT, 'vo', 'script.json')))
    outdir = os.path.join(ROOT, 'public', 'vo')
    os.makedirs(outdir, exist_ok=True)
    index_path = os.path.join(outdir, 'vo.json')
    index = json.load(open(index_path)) if os.path.exists(index_path) and not force else {}
    lines = spec['lines']
    for i, line in enumerate(lines):
        sid = line['scene']
        mp3 = os.path.join(outdir, f'{sid}.mp3')
        if sid in index and index[sid]['text'] == line['text'] and os.path.exists(mp3) and not force:
            continue
        body = {
            'text': line['text'],
            'model_id': spec['voice']['model'],
            'voice_settings': spec['settings'],
            'previous_text': lines[i - 1]['text'] if i else None,
            'next_text': lines[i + 1]['text'] if i + 1 < len(lines) else None,
        }
        res = json.loads(post(f"/v1/text-to-speech/{spec['voice']['id']}/with-timestamps?output_format=mp3_44100_128", body))
        with open(mp3, 'wb') as f:
            f.write(base64.b64decode(res['audio_base64']))
        index[sid] = {
            'file': f'vo/{sid}.mp3',
            'at': line['at'],
            'dur': round(duration(mp3), 3),
            'text': line['text'],
            'words': words(res['alignment']),
        }
        print(f"{sid}: {index[sid]['dur']:.2f} s  {line['text'][:60]}")
        json.dump(index, open(index_path, 'w'), indent=1)
    for line in lines:
        index[line['scene']]['at'] = line['at']
    json.dump(index, open(index_path, 'w'), indent=1)
    print('total speech', round(sum(v['dur'] for v in index.values()), 1), 's')


def sfx(force):
    for name, (text, secs) in SFX.items():
        path = os.path.join(ROOT, 'public', 'audio', f'el-{name}.mp3')
        if os.path.exists(path) and not force:
            continue
        audio = post('/v1/sound-generation', {'text': text, 'duration_seconds': secs, 'prompt_influence': 0.6}, 'audio/mpeg')
        with open(path, 'wb') as f:
            f.write(audio)
        print(name, round(duration(path), 2), 's')


def music(seconds, force):
    path = os.path.join(ROOT, 'public', 'audio', 'el-score.mp3')
    if os.path.exists(path) and not force:
        return
    prompt = (
        'Instrumental score for a sleek, minimal tech product launch film. Warm analog synth pulse at 104 BPM, '
        'soft felt piano motif, tight muted kick and light percussion, clean and confident, optimistic, '
        'no vocals. Calm under narration, gently building energy towards a bright, resolved ending.'
    )
    audio = post('/v1/music', {'prompt': prompt, 'music_length_ms': int(seconds * 1000)}, 'audio/mpeg')
    with open(path, 'wb') as f:
        f.write(audio)
    print('score', round(duration(path), 1), 's')


if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else ''
    force = '--force' in sys.argv
    if cmd == 'vo':
        vo(force)
    elif cmd == 'sfx':
        sfx(force)
    elif cmd == 'music':
        music(float(sys.argv[2]), force)
    else:
        sys.exit(__doc__)
