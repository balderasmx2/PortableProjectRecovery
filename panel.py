"""Run a private loopback desk in a compact native GTK window."""
import os,re,subprocess,sys,signal
from pathlib import Path
from urllib.parse import urlsplit
import gi
gi.require_version('Gtk','3.0')
gi.require_version('WebKit2','4.1')
from gi.repository import Gtk,WebKit2,GLib,Gdk

ROOT=Path(__file__).resolve().parent
def recent():
    cases=[f for f in (ROOT/'runs').glob('rc-*/project.zip') if re.fullmatch('rc-[0-9a-f]{10}',f.parent.name)]
    last=ROOT/'runs'/'.panel-case'
    if last.exists():
        saved=last.read_text().strip()
        if any(f.parent.name==saved for f in cases):return saved
    def touched(f):
        events=f.parent/'events.jsonl'
        return (events if events.exists() else f).stat().st_mtime
    return max(cases,key=touched).parent.name if cases else ''

def main():
    key=sys.argv[1] if len(sys.argv)>1 else 'home'
    poster=key=='poster'
    catalog=key=='catalog'
    timeline=key=='timeline'
    audio=key=='stems'
    live=key=='live'
    if key=='home' or live or audio or timeline or catalog or poster:key=''
    if key and (not re.fullmatch('rc-[0-9a-f]{10}',key) or not (ROOT/'runs'/key/'project.json').is_file()):
        raise SystemExit('Unknown case ID')
    server=subprocess.Popen([str(ROOT/'go'),'desk',key],cwd=ROOT,env=dict(os.environ,HEADLESS='1'),stdout=subprocess.PIPE,text=True)
    try:
        url=server.stdout.readline().strip()
        if not url.startswith('http://127.0.0.1:'):raise RuntimeError('Desk failed to start')
        print(url,flush=True)
        base=url.split('#')[0]
        window=Gtk.Window(title='Project Recovery · Studio')
        screen=Gdk.Display.get_default().get_primary_monitor() or Gdk.Display.get_default().get_monitor(0)
        rect=screen.get_workarea()
        width=min(1140,int(rect.width*.89)) if timeline or not (live or audio) else min(560,max(400,int(rect.width*.36)))
        window.set_default_size(width,max(460,rect.height-98))
        window.move(rect.x+rect.width-width-12,rect.y+34)
        window.connect('destroy',lambda *_: Gtk.main_quit())
        ctx=WebKit2.WebContext.new_ephemeral()
        view=WebKit2.WebView.new_with_context(ctx)
        view.get_settings().set_hardware_acceleration_policy(WebKit2.HardwareAccelerationPolicy.NEVER)
        def policy(web,decision,kind):
            if kind in (WebKit2.PolicyDecisionType.NAVIGATION_ACTION,WebKit2.PolicyDecisionType.NEW_WINDOW_ACTION):
                uri=decision.get_navigation_action().get_request().get_uri()
                if not (uri.startswith(base) or uri.startswith('blob:'+base.split('/',3)[0]+'//'+urlsplit(base).netloc+'/')):
                    decision.ignore();return True
            return False
        def destination(job,name):
            dialog=Gtk.FileChooserDialog(title='Save export',transient_for=window,action=Gtk.FileChooserAction.SAVE)
            dialog.add_buttons('Cancel',Gtk.ResponseType.CANCEL,'Save',Gtk.ResponseType.OK)
            dialog.set_current_name(Path(name).name)
            dialog.set_do_overwrite_confirmation(False)
            while dialog.run()==Gtk.ResponseType.OK:
                dest=Path(dialog.get_filename())
                if dest.exists():
                    dialog.set_title('Choose a new filename to keep the existing file')
                    continue
                job.set_destination(dest.as_uri())
                break
            else:job.cancel()
            dialog.destroy()
            return True
        ctx.connect('download-started',lambda _,job:job.connect('decide-destination',destination))
        view.connect('decide-policy',policy)
        def remember(web,_):
            uri=web.get_uri() or ''
            selected=urlsplit(uri).fragment
            if uri.startswith(base) and re.fullmatch('rc-[a-f0-9]{10}',selected) and (ROOT/'runs'/selected/'project.json').is_file():
                (ROOT/'runs'/'.panel-case').write_text(selected)
        view.connect('notify::uri',remember)
        window.add(view);window.show_all()
        view.load_uri(base+'?tab=art&sample=1' if poster else base+'?tab=catalog&sample=1' if catalog else base+'timeline/Review.html' if timeline else base+'?tab=audio' if audio else base+'live' if live else url)
        GLib.unix_signal_add(GLib.PRIORITY_DEFAULT,signal.SIGTERM,Gtk.main_quit)
        Gtk.main()
    finally:
        server.terminate()
        server.wait(timeout=5)
if __name__=='__main__':main()
