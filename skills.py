"""Retrieve one procedure at a time and compact successful, repeatable actions."""
import hashlib
import json
import re
import yaml

from agent import DATA, tool
from browser import stable_url

ROOT = DATA/'skills'
# Only actions with a fresh read-back make repeatable steps. Never replay a form,
# a shell command, a message, or a write from the chat log.
READS = {'speaker_volume':set(), 'media_players':set(), 'inbox_count':set(),
         'list_files':{'directory','pattern'}, 'app_find':{'query'}}


def specialty(group):
    # Web search and web playback operate on the same browser session.
    return 'browser' if group=='music' else group


def slug(name):
    return re.sub('[^a-z0-9]+','-',name.lower()).strip('-')


def repeatable(name,args):
    if name=='app_open':
        return set(args)=={'desktop_id'} and args['desktop_id'].endswith('.desktop')
    if name=='play_video':
        url = args.get('url')
        return (bool(url) and stable_url(url)==url and set(args)<={'url','fullscreen'}
                and isinstance(args.get('fullscreen',False),bool))
    return name in READS and args.keys() <= READS[name]


def shortcut_spec(label,description,steps):
    schema = dict(name='run_'+label.replace('-','_'),description=description,
                  parameters=dict(type='object',properties={},required=[]))
    return dict(schema=schema,steps=steps)


def sections(name,body):
    """Keep the shared preamble and every original line of each Markdown section."""
    if '```' in body or '~~~' in body:
        return {}
    blocks = re.split(r'(?m)(?=^##[ \t]+)',body)
    parts = {}
    for block in blocks[1:]:
        title,_,text = block.partition('\n')
        key = name+'-'+slug(title)
        if not text.strip() or not slug(title) or key in parts:
            return {}
        parts[key] = (title[2:].strip(),blocks[0]+block)
    return parts


class Skills:
    def __init__(self, agent, owner=None):
        self.owner = owner
        self.agent = agent
        self.active = {}

    def refresh(self, question, *, maintenance=False):
        self.lesson = question if re.search(
            r'\bteach\b|\b(?:save|replace|update|revise|edit|create|change|fix|build)\b.*?\b(?:skill|plugin|tool)\b',
            question, re.I) else ''
        self.active.clear()
        self.completed = []
        self.failed = False
        self.sources = {}
        self.library = {}
        self.derived = set()
        self.sections = {}
        self.load_errors = []
        row = self.agent.db.execute("SELECT payload FROM events WHERE kind='maintenance' ORDER BY id DESC LIMIT 1").fetchone()
        self.review = json.loads(row[0]) if row else {}
        self.catalog = {}
        self.metadata = {}
        for path in sorted(ROOT.glob('*/SKILL.md')):
            try:
                text = path.read_text()
                _, header, body = text.split('---',2)
                self.sources[path.parent.name] = hashlib.sha256((path.parent.name+'\0'+text).encode()).hexdigest()
                meta = yaml.safe_load(header)
                data = meta.get('metadata',{})
                names = data.get('tools','').split()
                self.catalog[path.parent.name] = (meta['description'],body.strip(),names)
                self.metadata[path.parent.name] = data
            except (ValueError,TypeError,KeyError,AttributeError,yaml.YAMLError) as exc:
                self.load_errors.append(f'Cannot load {path}: {exc}')
                self.agent.status(self.load_errors[-1])

        if not maintenance and not self.lesson:
            self.apply_plans(self.review)
        self.library = self.libraries()

    def apply_plans(self,review):
        # Changes are derived from the exact source. Editing the Markdown wins immediately.
        for name,plan in review.get('plans',{}).items():
            if name not in self.catalog or self.sources[name]!=plan['source']:
                continue
            description,body,tools = self.catalog[name]
            if 'shortcut' in plan:
                self.metadata[name].update(shortcut=plan['shortcut'],receipts=plan['receipts'])
            elif 'split' in plan:
                parts = sections(name,body)
                if list(parts)!=plan['split'] or self.catalog.keys() & parts.keys():
                    continue
                for key,(title,text) in parts.items():
                    # Narrow a section only to tools explicitly mentioned and already in its suite.
                    words = set(re.findall(r'\w+',text.rsplit('##',1)[-1]))
                    local = [k for k,f in self.agent.builtins.items()
                             if k in words and (k in tools or f.group in tools)]
                    self.catalog[key] = (title,text,local or tools)
                    self.metadata[key] = dict(owner=self.metadata[name].get('owner'))
                    self.sections[key] = name
                self.catalog[name] = (description,'I use use_skill for the relevant section: '+', '.join(parts),[])
                self.derived.update([name,*parts])

    def owner_for(self,tools):
        for name in tools:
            fn = self.agent.builtins.get(name)
            group = fn.group if fn else name
            if group not in ('core','paging','memory') and (fn or any(f.group==group for f in self.agent.builtins.values())):
                return specialty(group)
        return self.owner or 'general'

    def libraries(self):
        return {k:self.metadata[k].get('owner') or self.owner_for(v[2]) for k,v in self.catalog.items()}

    def local(self,name):
        return self.library[name] in (self.owner,'general')

    def routine(self):
        # Only the worker that performed the actions nominates them. No inference on the live path.
        if not self.owner or self.failed or self.lesson or not self.completed or len(self.active)!=1:
            return
        skill, = self.active
        if skill in self.derived or self.metadata[skill].get('shortcut'):
            return
        name,_,result,receipt = self.completed[-1]
        if (name in ('play_music','play_video','media') and result.get('verified') and stable_url(result['url'])
                and any(n in ('play_music','play_video') for n,_,_,_ in self.completed)):
            receipts = [receipt]
        elif len({n for n,_,_,_ in self.completed})>1 and all(
                n in READS and repeatable(n,a) for n,a,_,_ in self.completed):
            receipts = [r for _,_,_,r in self.completed]
        else:
            return
        return dict(owner=self.owner,skill=skill,source=self.sources.get(skill),receipts=receipts)

    def starters(self, pc):
        """One-time setup. Keep existing user edits and never launch an app during discovery."""
        if pc['outputs'] and 'sound-check' not in self.catalog and {'speaker_volume','media_players'}<=self.agent.tools.keys():
            self.shortcut('sound-check','Check speaker volume and current playback.',
                          'I report volume first, then what is playing.',
                          ['speaker_volume','media_players'],
                          [dict(tool=n,args={}) for n in ('speaker_volume','media_players')])
        for role,task in [('documents','document'),('spreadsheets','spreadsheet')]:
            app = pc['defaults'].get(role)
            label = 'new-'+task
            if app and 'app_open' in self.agent.tools and label not in self.catalog:
                self.shortcut(label,f"Open {app['name']} to start a new {task}.",
                              "I use the desktop default unless asked otherwise. A launch leaves the file unsaved.",
                              ['app_find','app_open'],[dict(tool='app_open',args=dict(desktop_id=app['desktop_id']))])

    @tool('memory')
    def save_skill(self, name:str, description:str, instructions:str, tools:str=''):
        """I save a workflow with its name, when it applies, my method and space-separated tool or group names."""
        name = slug(name).removesuffix('-skill')
        if not name or not description.strip() or not instructions.strip():
            raise ValueError('Supply name, description and instructions')
        names = list(dict.fromkeys(re.findall(r'\w+',tools)))
        known = self.agent.tools
        missing = set(names) - known.keys() - {f.group for f in known.values()}
        if missing:
            raise ValueError('Unknown tools: '+', '.join(sorted(missing))+'. Load their group or build the plugin first.')
        if name in self.catalog and not self.local(name):
            raise ValueError(f'{name} belongs to {self.library[name]}. I can delegate the edit.')
        return self.write(name,description,instructions,names)

    def write(self,name,description,instructions,names,**extra):
        path = ROOT/name/'SKILL.md'
        path.parent.mkdir(parents=True,exist_ok=True)
        extra.setdefault('owner',self.owner_for(names))
        data = dict(tools=' '.join(names),**extra)
        meta = dict(name=name,description=description,metadata=data)
        text = '---\n'+yaml.safe_dump(meta,sort_keys=False,allow_unicode=True)+'---\n\n'+instructions.strip()+'\n'
        temp = path.with_suffix('.tmp')
        temp.write_text(text)
        temp.replace(path)
        if path.read_text()!=text:
            raise IOError('Skill write did not verify')
        self.catalog[name] = (description,instructions,names)
        self.metadata[name] = data
        self.library[name] = data['owner']
        self.sources[name] = hashlib.sha256((name+'\0'+text).encode()).hexdigest()
        return dict(saved=name,path=path,tools=names,verified=True)

    def bind(self, shortcut):
        """Expose the saved schema only while its skill is loaded."""
        schema, steps = shortcut['schema'], shortcut['steps']
        if not steps or not all(repeatable(s['tool'],s['args']) for s in steps):
            raise ValueError('Unsupported shortcut steps')
        @tool(self.agent.builtins[steps[0]['tool']].group)
        def run():
            results = []
            for step in steps:
                self.agent.check()
                name, args = step['tool'], step['args']
                result = self.agent.builtins[name](**args)
                results.append(dict(tool=name,result=result))
            return results[0]['result'] if len(results)==1 else results
        run.__name__, run.parameters = schema['name'], schema['parameters']
        run.__doc__ = 'I run my saved routine — '+schema['description']
        if run.__name__ in self.agent.tools:
            raise ValueError('Shortcut name in use')
        self.agent.tools[run.__name__] = run
        return run.__name__

    @tool('core')
    def use_skill(self, name:str=''):
        """I list methods in my workspace or load one by name."""
        name = slug(name)
        if not name:
            return {k:v[0] for k,v in self.catalog.items() if self.local(k)}
        if name not in self.catalog or not self.local(name):
            raise ValueError('No such skill in my workspace. I can list mine with use_skill().')
        if name in self.active:
            return dict(skill=name,instructions=self.catalog[name][1])
        _, body, names = self.catalog[name]
        data = self.metadata[name]
        tools = [k for k,f in self.agent.tools.items() if k in names or f.group in names]
        if data.get('shortcut') and not self.lesson:
            try:
                command = self.bind(data['shortcut'])
                tools.append(command)
                if data.get('learned'):
                    body = f'I call {command} for this routine. I can read the original method with use_skill("{name}") for variations.'
                else:
                    body = f'I use {command} for the saved routine.\n'+body
            except (KeyError,TypeError,ValueError,AttributeError) as exc:
                self.agent.log('shortcut_unavailable',name=name,reason=str(exc))
        if name in self.sections:
            self.active.pop(self.sections[name],None)
        self.active[name] = body
        self.agent.pinned.update(tools)
        self.agent.log('skill',name=name,tools=tools,owner=self.owner)
        self.agent.status('Using skill '+name)
        return dict(skill=name,tools=tools)

    def reading(self, previous=()):
        """Use current Markdown, including edits to a method used on an earlier read."""
        if self.lesson:
            return {}
        reading = {'files','read_file','proofread','reading','consult_source','ask_document'}
        def methods(names):
            return {k:self.catalog[k][1] for k in names if k in self.catalog
                    and (not self.catalog[k][2] or reading.intersection(self.catalog[k][2]))}
        return methods(self.active) or methods(previous)

    def labels(self):
        return [k.replace('-',' ')+' '+v[0] for k,v in self.catalog.items()]

    def match(self, query, vector, group_score):
        labels = {k:v for k,v in self.catalog.items() if self.local(k)}
        if not labels:
            return {}
        descriptions = [k.replace('-',' ')+' '+v[0] for k,v in labels.items()]
        scores = {k:float(vector @ v) for k,v in zip(labels,self.agent.vectors(descriptions))}
        words = '-'+slug(query)+'-'
        named = [k for k in labels if '-'+k+'-' in words]
        best = max(named,key=len) if named else max(scores,key=scores.get)
        if named or scores[best]>max(.60,group_score):
            if not any(self.sections.get(k)==best for k in self.active):
                self.use_skill(best)
        return {k:round(score,4) for k,score in scores.items() if score>.60 or k in named}

    def shortcut(self,label,description,body,tools,steps,receipts=()):
        spec = shortcut_spec(label,description,steps)
        self.write(label,description,body,tools,learned=self.metadata.get(label,{}).get('learned',bool(receipts)),
                   shortcut=spec,receipts=receipts)
        self.agent.log('learned' if receipts else 'starter',skill=label,receipts=receipts,tool=spec['schema']['name'])
        self.agent.status('Learned super-tool '+label)
