# python3 setup.py TAG  (run with the friend's token bound to api.github.com) -> verify, create public repo gt-render, push workflow, dispatch
import sys, json, base64, time, os, urllib.request
API = 'https://api.github.com'; TAG = sys.argv[1]
def req(m, u, d=None):
    r = urllib.request.Request(API + u, method=m, data=json.dumps(d).encode() if d is not None else None,
                               headers={'User-Agent': 'hark', 'Accept': 'application/vnd.github+json', 'Authorization': 'Bearer ' + os.environ['FT']})
    try:
        with urllib.request.urlopen(r, timeout=60) as f: return f.status, json.loads(f.read() or b'{}'), dict(f.headers)
    except urllib.error.HTTPError as e:
        b = e.read(); return e.code, (json.loads(b) if b.startswith(b'{') else {'raw': b[:300].decode(errors='ignore')}), dict(e.headers)
out = {'tag': TAG}
st, u, h = req('GET', '/user'); out['user_status'] = st
if st != 200: print(json.dumps(out)); json.dump(out, open(TAG + '.json', 'w')); sys.exit(1)
login = u['login']; out['login'] = login; out['scopes'] = h.get('X-OAuth-Scopes') or h.get('x-oauth-scopes'); out['created'] = u.get('created_at')
st, r, _ = req('POST', '/user/repos', {'name': 'gt-render', 'private': False, 'auto_init': True, 'description': 'render helper'})
out['create'] = st if st != 201 else 'created'
if st not in (201, 422): out['create_err'] = r.get('message'); print(json.dumps(out)); json.dump(out, open(TAG + '.json', 'w')); sys.exit(1)
time.sleep(3)
st, r, _ = req('GET', f'/repos/{login}/gt-render'); out['repo'] = st; out['private'] = r.get('private'); out['branch'] = r.get('default_branch')
br = r.get('default_branch', 'main')
wf = open('.github/workflows/gt-render.yml', 'rb').read()
st, cur, _ = req('GET', f'/repos/{login}/gt-render/contents/.github/workflows/gt-render.yml?ref={br}')
body = {'message': 'add gt-render workflow', 'content': base64.b64encode(wf).decode(), 'branch': br}
if st == 200: body['sha'] = cur['sha']
st, r, _ = req('PUT', f'/repos/{login}/gt-render/contents/.github/workflows/gt-render.yml', body); out['put_wf'] = st
if st not in (200, 201): out['put_err'] = r.get('message'); print(json.dumps(out)); json.dump(out, open(TAG + '.json', 'w')); sys.exit(1)
req('PUT', f'/repos/{login}/gt-render/actions/permissions', {'enabled': True, 'allowed_actions': 'all'})
req('PUT', f'/repos/{login}/gt-render/actions/permissions/workflow', {'default_workflow_permissions': 'write'})
for k in range(6):
    time.sleep(5)
    st, r, _ = req('POST', f'/repos/{login}/gt-render/actions/workflows/gt-render.yml/dispatches', {'ref': br, 'inputs': {'tag': TAG, 'wait_min': os.environ.get('WAIT_MIN', '260')}})
    if st == 204: break
out['dispatch'] = st
if st != 204: out['dispatch_err'] = r.get('message')
time.sleep(6)
st, r, _ = req('GET', f'/repos/{login}/gt-render/actions/runs?per_page=1')
if st == 200 and r.get('workflow_runs'): out['run'] = r['workflow_runs'][0]['id']; out['run_status'] = r['workflow_runs'][0]['status']
print(json.dumps(out)); json.dump(out, open(TAG + '.json', 'w'))
