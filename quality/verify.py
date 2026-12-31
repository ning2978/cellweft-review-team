"""Run the complete local suite from any directory. Does not query external services."""
from pathlib import Path
import subprocess, os, sys, re, json, shutil
root=Path(__file__).resolve().parents[1]
env=dict(os.environ,PYTHONUTF8='1',PYTHONDONTWRITEBYTECODE='1')
def run(cmd):
    p=subprocess.run(cmd,cwd=root,env=env,capture_output=True,encoding='utf8',errors='replace')
    if p.returncode:
        print(p.stdout,p.stderr);raise SystemExit(p.returncode)
    return p.stdout+p.stderr
def py(*parts):
    return run([sys.executable,'-B',*parts])
if __name__=='__main__':
    s='.agents/skills/run-research-team/scripts/'
    count=0
    for f in [s+'test_reader_stage.py',s+'test_outline_overlap.py','research/test_handoff.py',
              'quality/coverage/test_coverage.py','quality/benchmark/test_benchmark.py',
              'quality/arbitration/test_arbitration.py','quality/selection/test_selection.py',
              'quality/test_links.py','quality/writing/test_qc57.py']:
        msg=py(f);match=re.search(r'Ran (\d+) test',msg)
        if not match or int(match[1])<1:raise SystemExit('No tests: '+f)
        count+=int(match[1]);print(f,match[1],'OK')
    for project in ('station','library','museum'):
        report=json.loads(py('quality/project.py','quality/pilot/'+project+'/ledger.json'))
        print(project, 'pending annotations',len(report['pending']))
    snap=json.loads(py('quality/ledger.py','diff','quality/pilot/station/ledger.json','quality/pilot/station/snapshot.json'))
    if snap['affected']:raise SystemExit('Station pilot snapshot changed')
    score=json.loads(py('quality/benchmark/benchmark.py','score','quality/pilot/sample.json'))
    if score!=json.loads((root/'quality/pilot/pilot_score.json').read_text(encoding='utf-8-sig')):raise SystemExit('Score changes')
    for group in 'AB':
        sample='quality/pilot/comparison/'+group
        got=json.loads(py('quality/benchmark/benchmark.py','score',sample+'.json'))
        if got!=json.loads((root/(sample+'-score.json')).read_text(encoding='utf-8-sig')):raise SystemExit('Comparison score changed')
    base='quality/pilot/station/'
    actual=json.loads(py('quality/project.py',base+'ledger.json','--review',base+'review.json','--frozen',base+'panel.png'))
    if actual!=json.loads((root/(base+'status.json')).read_text(encoding='utf-8-sig')):raise SystemExit('Review result changed')
    print('Tests passed',count)
    if shutil.which('node'):print(run(['node',s+'figure_assets.cjs','check']).strip())
    else:print('Node unavailable. Asset verification skipped.')
