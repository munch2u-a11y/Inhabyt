"""The setup window runs on system GTK before Inhabyt's Python environment exists."""
import json
import os
import shutil
import hardware
from pathlib import Path
import re
import signal
import subprocess
import threading

import gi
gi.require_version('Gtk','3.0')
gi.require_version('Gdk','3.0')
from gi.repository import Gdk, GdkPixbuf, GLib, Gtk

ROOT = Path(__file__).resolve().parent
ICON = str(ROOT/'inhabyt.svg')


def style(program):
    GLib.set_prgname(program)
    Gdk.set_program_class(program)
    Gtk.Window.set_default_icon_from_file(ICON)
    css = Gtk.CssProvider()
    css.load_from_path(str(ROOT/'inhabyt.css'))
    Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(),css,
                                             Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)


def label(text, kind='detail'):
    widget = Gtk.Label(label=text,xalign=0)
    widget.get_style_context().add_class(kind)
    return widget


def logo(size):
    return Gtk.Image.new_from_pixbuf(GdkPixbuf.Pixbuf.new_from_file_at_scale(ICON,size,size,True))


def light(state=''):
    dot = Gtk.Box(valign=Gtk.Align.CENTER,halign=Gtk.Align.CENTER,margin=7)
    dot.get_style_context().add_class('light')
    set_light(dot,state)
    return dot


def set_light(dot,state):
    ctx = dot.get_style_context()
    for name in ('on','active','error'):
        if state==name:
            ctx.add_class(name)
        else:
            ctx.remove_class(name)


def header(title,subtitle):
    row = Gtk.Box(spacing=16)
    row.add(logo(72))
    captions = Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=4,valign=Gtk.Align.CENTER)
    captions.add(label('INHABYT   /   LOCAL AGENT','eyebrow'))
    captions.add(label(title,'title'))
    captions.add(label(subtitle))
    row.add(captions)
    return row


def wizard():
    style('inhabyt-setup')
    os.environ['PATH'] = str(Path.home()/'.local/bin')+':'+os.environ['PATH']
    os.environ['OLLAMA_HOST'] = '127.0.0.1:11434'
    pc = hardware.computer()
    recommended = hardware.suggest(pc)
    saved = hardware.SAVED
    override = hardware.setting('MODEL')
    current = override or saved.get('model',recommended)
    window = Gtk.Window(title='Inhabyt Setup',border_width=26)
    window.set_position(Gtk.WindowPosition.CENTER)
    window.set_default_size(540,-1)
    layout = Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=18)
    window.add(layout)
    installed = (ROOT/'.venv/ready').exists() and (ROOT/'.venv/bin/python').exists()
    layout.add(header('Set up Inhabyt', f"{pc['system']}  ·  {pc['MemTotal']:.1f} GiB RAM"))
    options = Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=10)
    layout.add(options)
    def detail(text):
        line = label(text)
        line.set_line_wrap(True)
        line.set_max_width_chars(62)
        return line

    server = Gtk.Button()
    options.add(server)

    def check_server(*_):
        try:
            hardware.running()
        except OSError:
            server.set_label('Start Ollama' if shutil.which('ollama') else 'Install Ollama')
            server.set_sensitive(True)
            ready = False
        else:
            ready = bool(shutil.which('ollama'))
            server.set_label('Ollama connected locally' if ready else 'Install Ollama')
            server.set_sensitive(not ready)
        action.set_sensitive(ready)
        tune.set_sensitive(ready)
        launch.set_sensitive(ready)
        return False

    def start_server(*_):
        try:
            check_server()
            if not server.get_sensitive():
                return
            if shutil.which('ollama'):
                subprocess.Popen(['ollama','serve'],start_new_session=True)
                status.set_text('Starting the local Ollama service…')
            elif shutil.which('x-terminal-emulator') and shutil.which('curl'):
                subprocess.Popen(['x-terminal-emulator','-e','sh','-c',
                                  'curl -fsSL https://ollama.com/install.sh | sh; echo "Press Enter to close"; read line'])
                status.set_text('Finish the official installer in the terminal, then check again.')
            else:
                Gtk.show_uri_on_window(window,'https://ollama.com/download/linux',0)
            GLib.timeout_add(1500,check_server)
        except OSError as exc:
            status.set_text(str(exc))

    server.connect('clicked',start_server)
    cards = [f"{g['name']}  ·  {g['total']:g} GiB VRAM" for g in pc['cards']]
    options.add(detail('\n'.join(cards) or 'No NVIDIA reading. Setup will check placement with Ollama.'))
    options.add(label('Conversation and reasoning','section'))
    model = Gtk.ComboBoxText()
    for name in dict.fromkeys((*hardware.MODELS,current)):
        model.append(name,name+('   ·   suggested for this computer' if name==recommended else ''))
    model.set_active_id(current)
    model.set_sensitive(not override)
    options.add(model)
    options.add(label('How will you use this computer?','section'))
    goal = Gtk.Entry(placeholder_text='Everyday desktop, gaming, dedicated assistant…')
    options.add(goal)
    usage = Gtk.ComboBoxText()
    usage.append('auto','Let the helper choose how much memory to leave free')
    for key,space in hardware.SPACE.items():
        usage.append(key,f'{key.capitalize()} use   ·   leave {space} GiB free')
    usage.set_active_id('auto')
    options.add(usage)
    options.add(detail('The local setup helper will try different context sizes and check how much memory is left for your apps.'))
    choices = Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=10)
    layout.add(choices)
    windows = Gtk.ComboBoxText()
    report = None
    panel = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
    panel.get_style_context().add_class('panel')
    layout.add(panel)
    dots = []
    for title,description in [
        ('This computer','Check the desktop, audio tools and Ollama'),
        ('App and browser','Python environment and Chromium'),
        ('Voice and hearing','Piper speech and Whisper recognition'),
        ('Local models','Conversation, vision and memory'),
        ('Shortcuts','Inhabyt and Inhabyt Setup in Applications')]:
        if dots:
            panel.add(Gtk.Separator())
        row = Gtk.Box(spacing=10,margin=12)
        dot = light()
        dots.append(dot)
        row.add(dot)
        words = Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=2)
        words.add(label(title,'section'))
        words.add(label(description))
        row.add(words)
        panel.add(row)
    desktop = Gtk.CheckButton(label='Add Inhabyt and Inhabyt Setup to my desktop')
    desktop.set_active(True)
    options.add(desktop)
    summary = f"Current setting · {saved['model']} · {saved['context']:,} tokens" if saved else 'Existing models will be reused.'
    status = label(summary)
    status.set_line_wrap(True)
    status.set_max_width_chars(60)
    status.set_selectable(True)
    layout.add(status)
    buttons = Gtk.Box(spacing=10)
    layout.add(buttons)
    guide = Gtk.Button(label='Open guide')
    guide.connect('clicked',lambda *_: Gtk.show_uri_on_window(window,(ROOT/'README.md').as_uri(),0))
    buttons.add(guide)
    tune = Gtk.Button(label='Calibrate')
    buttons.pack_end(tune,False,False,0)
    action = Gtk.Button(label='Refresh installation' if installed else 'Install Inhabyt')
    launch = Gtk.Button(label='Open Inhabyt')
    def back(*_):
        nonlocal report
        report = None
        windows.remove_all()
        for w in choices.get_children():
            choices.remove(w)
        options.show()
        tune.show()
        action.show()
        launch.set_label('Open Inhabyt')
        status.set_text(summary)
        check_server()

    def open_app(*_):
        if report:
            report['context'] = int(windows.get_active_id())
            try:
                hardware.save(report)
            except OSError as exc:
                status.set_text(str(exc))
                return
        os.execl(str(ROOT/'inhabyt'),'inhabyt')
    launch.connect('clicked',open_app)
    (launch if installed else action).get_style_context().add_class('primary')
    buttons.pack_end(launch,False,False,0)
    buttons.pack_end(action,False,False,0)
    process = None
    stage = -1

    def update(line):
        nonlocal stage
        if line.startswith('==> '):
            stage += 1
            for i,dot in enumerate(dots):
                set_light(dot,'on' if i<stage else 'active' if i==stage else '')
            status.set_text(line[4:]+'…')
        elif '%' in line and stage==3:
            status.set_text(line)

    def finished(error, result):
        nonlocal process,report,installed
        process = None
        panel.hide()
        if error:
            options.show()
            action.set_label('Retry installation')
            action.show()
            tune.set_visible(installed)
            launch.set_visible(installed)
            check_server()
            status.set_text(error)
            return
        if not result:
            installed = True
            action.set_label('Refresh installation')
            run(True)
            return
        report = result
        plan = report['plan']
        choices.add(label(f"{report['model']}  ·  {plan['use'].capitalize()} use",'section'))
        choices.add(detail(plan['reason']))
        choices.add(detail(f"Target free memory · {hardware.SPACE[plan['use']]} GiB     Model limit · {report['native']:,} tokens"))
        for row in report['tests']:
            size = row['context']
            if 'speed' not in row:
                choices.add(detail(f'{size:,} · '+row['issues'][0]))
                continue
            free = row['free_vram']
            space = f"{free:g} GiB VRAM free" if free is not None else f"{row['free_ram']:g} GiB RAM free"
            placement = 'GPU' if row['gpu'] else 'CPU or mixed'
            info = f"{size:,}   ·   {placement}   ·   {row['speed']:g} tok/s   ·   {space}"
            if row['issues']:
                info += '  —  '+', '.join(row['issues'])
            choices.add(detail(info))
            note = '   ·   suggested' if size==report['context'] and not row['issues'] else ''
            windows.append(str(size),f'{size:,} tokens'+note)
        choices.add(label('Working context','section'))
        choices.add(windows)
        change = Gtk.Button(label='Change setup')
        change.connect('clicked',back)
        choices.add(change)
        windows.set_active_id(str(report['context']))
        choices.show_all()
        status.set_text('Short setup replies measured with memory enabled. Longer prompts can take more time.')
        if not any(not row['issues'] for row in report['tests']):
            status.set_text('No size met every target. Try a smaller model or use the fallback shown.')
        launch.set_label('Save and open Inhabyt')
        launch.get_style_context().add_class('primary')
        launch.show()
        launch.grab_focus()

    def watch(child, calibrating):
        last = ''
        for raw in child.stdout:
            line = re.sub(r'\x1b\[[0-9;?]*[a-zA-Z]','',raw).strip()
            if line:
                last = line
                if not calibrating:
                    GLib.idle_add(update,line)
                elif line.startswith(('Warming','Trying','Downloading')):
                    GLib.idle_add(status.set_text,line)
        if child.wait():
            GLib.idle_add(finished,last or 'Setup stopped.',None)
        else:
            try:
                result = json.loads(last) if calibrating else None
            except ValueError:
                GLib.idle_add(finished,'Setup returned no calibration results.',None)
                return
            GLib.idle_add(finished,'',result)

    def run(calibrating):
        nonlocal process,stage
        stage = -1
        if calibrating:
            args = [str(ROOT/'.venv/bin/python'),'-u',str(ROOT/'hardware.py'),
                    goal.get_text().strip() or 'I use this as my everyday desktop.',usage.get_active_id()]
            status.set_text('Checking local models…')
        else:
            args = [str(ROOT/'setup')]
            if desktop.get_active():
                args.append('--desktop')
        try:
            process = subprocess.Popen(args,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                                       env=dict(os.environ,INHABYT_MODEL=model.get_active_id()),
                                       text=True,errors='replace',start_new_session=True)
        except OSError as exc:
            finished(str(exc),None)
            return
        options.hide()
        panel.set_visible(not calibrating)
        launch.hide()
        action.hide()
        tune.hide()
        threading.Thread(target=watch,args=(process,calibrating),daemon=True).start()

    def close(*_):
        if process and process.poll() is None:
            os.killpg(process.pid,signal.SIGTERM)
        Gtk.main_quit()

    action.connect('clicked',lambda *_: run(False))
    tune.connect('clicked',lambda *_: run(True))
    window.connect('destroy',close)
    panel.show_all()
    panel.set_no_show_all(True)
    panel.hide()
    window.show_all()
    tune.set_visible(installed)
    check_server()
    launch.set_visible(installed)
    (launch if installed else action).grab_focus()
    Gtk.main()


if __name__=='__main__':
    wizard()
