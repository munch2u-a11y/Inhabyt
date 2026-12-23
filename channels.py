"""Bind a reply to its sender and outlet before the turn joins the work queue."""
from dataclasses import dataclass
import json
import time

import requests

from agent import DATA, pieces, setting
from identity import profile, speaker_for


@dataclass(frozen=True)
class Route:
    speaker: str
    channel: str
    aloud: bool = False
    chat_id: int = 0
    message_id: int = 0

    @property
    def label(self):
        return f'{self.speaker or "You"} · {self.channel}'

    def address(self):
        if self.channel=='Telegram':
            return dict(channel=self.channel,chat_id=self.chat_id,message_id=self.message_id)
        return dict(channel=self.channel,aloud=self.aloud)


class Channels:
    def __init__(self):
        self.local_speakers = {}
        self.aliases = {}
        self.telegram = {}
        path = DATA/'contacts.json'
        contacts = json.loads(path.read_text()) if path.exists() else {}
        for name,contact in contacts.items():
            for alias in [name,*contact.get('aliases',[])]:
                if self.aliases.setdefault(alias.casefold(),name)!=name:
                    raise ValueError(f'Ambiguous contact alias: {alias}')
            if 'telegram' in contact:
                chat = int(contact['telegram'])
                if self.telegram.setdefault(chat,name)!=name:
                    raise ValueError('Two contacts share a Telegram ID.')
        self.token = setting('TELEGRAM_TOKEN')

    def local(self,text,channel,aloud):
        current = self.local_speakers.get(channel,profile['user'])
        name = speaker_for(text,current)
        if name!=current:
            self.local_speakers[channel] = self.aliases.get(name.casefold(),name)
        return Route(self.local_speakers.get(channel,profile['user']),channel,aloud)

    def api(self,method,**params):
        try:
            response = requests.post(f'https://api.telegram.org/bot{self.token}/{method}',json=params)
            data = response.json()
        except (requests.RequestException,ValueError):
            # Request exception strings can include the bot token.
            raise ConnectionError('Telegram connection failed') from None
        if not data.get('ok'):
            raise RuntimeError(data.get('description','Telegram request failed'))
        return data['result']

    def listen(self,submit,status):
        """Poll direct messages from configured contacts. Local chat stays available offline."""
        if not self.token or not self.telegram:
            status('Telegram needs INHABYT_TELEGRAM_TOKEN and a contact in contacts.json.')
            return
        cursor = DATA/('telegram-'+self.token.partition(':')[0]+'.offset')
        offset = int(cursor.read_text()) if cursor.exists() else 0
        while True:
            try:
                updates = self.api('getUpdates',offset=offset,timeout=30,allowed_updates=['message'])
            except ConnectionError as exc:
                status(str(exc))
                time.sleep(5)
                continue
            except RuntimeError as exc:
                status(str(exc))
                return
            for update in updates:
                msg = update.get('message',{})
                chat = msg.get('chat',{})
                sender = msg.get('from',{}).get('id')
                offset = update['update_id']+1
                if (chat.get('type')=='private' and chat['id']==sender and
                        sender in self.telegram and msg.get('text')):
                    route = Route(self.telegram[sender],'Telegram',chat_id=sender,message_id=msg['message_id'])
                    submit(msg['text'],route)
                cursor.write_text(str(offset))

    def deliver(self,route,answer,agent,display):
        if route.channel=='Telegram':
            for part in pieces(answer,4096):
                sent = self.api('sendMessage',chat_id=route.chat_id,text=part,
                                reply_parameters=dict(message_id=route.message_id))
                if sent['chat']['id']!=route.chat_id:
                    raise RuntimeError('Telegram returned a different destination.')
                agent.log('delivery',turn=agent.last_turn,recipient=route.speaker,
                          **route.address(),sent_id=sent['message_id'])
            display(profile['name']+' → '+route.label,answer)
            return
        display(profile['name'],answer)
        if route.aloud:
            import voice
            agent.status('Speaking')
            frames = voice.speak(answer,agent.stop)
            agent.log('speech',turn=agent.last_turn,recipient=route.speaker,**route.address(),
                      frames=frames,interrupted=agent.stop.is_set())
