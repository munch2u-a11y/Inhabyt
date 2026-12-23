"""Installation settings shared by system Python, the setup helper and the agent."""
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
from urllib.request import urlopen


def setting(key, default=None):
    return os.getenv('INHABYT_' + key, os.getenv('CLOSEDAI_' + key, os.getenv('JUNE_' + key, default)))


DATA = Path(setting('DATA', Path(__file__).parent / 'data')).expanduser().resolve()
CONFIG = DATA/'hardware.json'
SAVED = json.loads(CONFIG.read_text()) if CONFIG.exists() else {}
API = 'http://127.0.0.1:11434/api/'
MODELS = ('qwen3.5:4b','qwen3.5:9b','qwen3.5:27b')
# Minimum free GiB for the rest of the desktop after a test turn.
SPACE = {'shared':2.5, 'balanced':1.5, 'dedicated':0.75}


def save(report):
    DATA.mkdir(parents=True,exist_ok=True)
    temp = CONFIG.with_suffix('.tmp')
    temp.write_text(json.dumps(report,indent=2)+'\n')
    temp.replace(CONFIG)


def ram():
    info = Path('/proc/meminfo').read_text().splitlines()
    return {row.split(':')[0]:round(int(row.split()[1])/2**20,2) for row in info
            if row.startswith(('MemTotal:', 'MemAvailable:'))}


def gpus():
    try:
        lines = subprocess.check_output(['nvidia-smi','--query-gpu=name,memory.total,memory.free',
                                         '--format=csv,noheader,nounits'],text=True,stderr=subprocess.DEVNULL)
        return [dict(name=name,total=int(total)/1024,free=int(free)/1024)
                for name,total,free in (row.split(', ') for row in lines.splitlines())]
    except (OSError,subprocess.CalledProcessError,ValueError):
        return []


def computer():
    cards = gpus()
    try:
        linux = platform.freedesktop_os_release().get('PRETTY_NAME','Linux')
    except OSError:
        linux = 'Linux'
    if 'microsoft' in platform.release().lower():
        linux += ' (WSL)'
    return dict(system=linux,**ram(),cards=cards)


def suggest(pc):
    largest = max((g['total'] for g in pc['cards']),default=0)
    if largest >= 24 and pc['MemTotal']>=24:
        return MODELS[2]
    return MODELS[1] if largest>=10 or (not largest and pc['MemTotal']>=24) else MODELS[0]


def running():
    with urlopen(API+'ps',timeout=5) as response:
        return {m['name']:m for m in json.load(response)['models']}


def calibrate(goal,usage):
    from agent import CHAT, WORKER, EMBED, post
    from memory import CHECK, REVISIONS, decision_model
    pc = computer()
    if usage!='auto':
        goal += f'\nMy chosen setup is {usage}.'
    if subprocess.run(['ollama','show',CHAT],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL).returncode:
        print('Downloading '+CHAT+'…')
        subprocess.run(['ollama','pull',CHAT],check=True)
    print('Warming up memory and local decisions…')
    if CHECK in REVISIONS:
        from persona import TONE
        decision_model().system_one(state=dict(previous=[],message=goal),questions=TONE)
    models = list(dict.fromkeys((CHAT,WORKER)))
    limits = []
    for model in models:
        info = post('show',model=model)['model_info']
        limits.append(info[info['general.architecture']+'.context_length'])
    native = min(limits)
    preference = setting('CONTEXT')
    windows = [int(preference)] if preference else sorted({min(native,n) for n in
               (10240,16384,32768,65536,131072,262144,native)})
    if max(windows)>native:
        raise ValueError(f'The context override exceeds the model window of {native:,}.')

    def release_oversized(target):
        # Ollama can reuse a larger allocation when asked for a smaller one.
        active = running()
        for name in models:
            if active.get(name,{}).get('context_length',0)>target:
                post('generate',model=name,keep_alive=0,stream=False)
        # A previous large window can leave the embedding model partially on CPU.
        embed = active.get(EMBED)
        if embed and pc['cards'] and embed['size_vram']<embed['size']:
            post('embed',model=EMBED,input='',keep_alive=0)

    release_oversized(min(windows))
    results = []
    plan = None
    for window in windows:
        print(f'Trying {window:,} tokens with {CHAT} and memory…')
        try:
            post('embed',model=EMBED,input=goal,truncate=False)
            rates = []
            for model in models:
                reply = post('chat',model=model,stream=False,think=False,truncate=False,
                    messages=[dict(role='system',content=(
                        "I'm Inhabyt’s local setup helper. I match the user's plans to shared (other heavy apps), "
                        "balanced (everyday desktop) or dedicated (mostly running the agent). "
                        "I explain my choice in one short sentence.")),
                        dict(role='user',content=goal+'\nComputer: '+json.dumps(pc))],
                    format=dict(type='object',required=['use','reason'],properties=dict(
                        use=dict(type='string',enum=list(SPACE) if usage=='auto' else [usage]),reason=dict(type='string'))),
                    options=dict(num_ctx=window,temperature=0))
                if reply.get('done_reason')!='stop':
                    raise ValueError('The setup helper could not complete its reply.')
                if plan is None:
                    plan = json.loads(reply['message']['content'])
                rates.append(reply['eval_count']*1e9/reply['eval_duration'])
            # Exercise retrieval again after model loading to catch eviction in either direction.
            post('embed',model=EMBED,input='Which apps do I use?',truncate=False)
            active = running()
            cards = gpus()
            loaded = [active.get(m,{}) for m in models]
            together = all(m.get('context_length')==window for m in loaded) and EMBED in active
            loaded.append(active.get(EMBED,{}))
            gpu = all(m and m['size_vram']==m['size'] for m in loaded)
            free = ram()['MemAvailable']
            space = min((g['free'] for g in cards),default=free)
            issues = []
            if not together:
                issues.append('model swap or different allocation')
            if not gpu and (cards or any(m.get('size_vram') for m in loaded)):
                issues.extend(name+' partly or fully on CPU' for name,m in zip([*models,EMBED],loaded)
                              if m and m['size_vram']<m['size'])
            if free<SPACE[plan['use']] or space<SPACE[plan['use']]:
                issues.append('low free memory')
            speed = round(min(rates),1)
            if results and speed<results[0]['speed']*.8:
                issues.append('slower replies')
            result = dict(context=window,speed=speed,gpu=gpu,free_ram=free,
                          free_vram=round(space,2) if cards else None,issues=issues)
            results.append(result)
            if issues or (not gpu and not preference):
                break
        except (RuntimeError,ValueError,OSError) as exc:
            if not results:
                raise
            print(f'Could not load {window:,} tokens: {exc}')
            results.append(dict(context=window,issues=[str(exc)]))
            break
    best = next((r for r in reversed(results) if not r['issues']),results[0])
    release_oversized(best['context'])
    print(json.dumps(dict(model=CHAT,worker=WORKER,native=native,computer=pc,plan=plan,
                          tests=results,context=best['context'])))


if __name__=='__main__':
    calibrate(sys.argv[1],sys.argv[2])
