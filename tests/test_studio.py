import json, subprocess, sys, time, urllib.request, os, socket
from pathlib import Path

def test_studio_http(tmp_path):
    with socket.socket() as s:
        s.bind(('127.0.0.1',0)); port=s.getsockname()[1]
    p=subprocess.Popen([sys.executable,'-m','ilbench.server.app'],env=dict(os.environ,STUDIO_PORT=str(port)),stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    base=f'http://127.0.0.1:{port}'
    def call(path,body=None):
        return json.load(urllib.request.urlopen(urllib.request.Request(base+'/api/'+path,data=None if body is None else json.dumps(body).encode(),headers={'Content-Type':'application/json'})))
    try:
        for _ in range(50):
            try: policies=call('policies'); break
            except OSError: time.sleep(.1)
        assert 'bc' in policies and 'smolvla' in policies
        assert call('config?policy=act')['policy']['name']=='act'
        f=tmp_path/'trials.json'; f.write_text('[{"success":true},{"success":false}]')
        j=call('launch',{'action':'evaluate','policy':'bc','trials':str(f)})
        for _ in range(50):
            d=call('detail?id='+j['id'])
            if d['job']['status']!='running': break
            time.sleep(.1)
        assert d['job']['status']=='completed' and '0.5' in d['log']
    finally: p.terminate(); p.wait(timeout=5)
