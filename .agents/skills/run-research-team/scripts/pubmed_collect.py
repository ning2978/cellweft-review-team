from pathlib import Path
import runpy,sys
if __name__=='__main__':
    base=Path(__file__).resolve().parents[4]/'quality'/'coverage'
    sys.path.insert(0,str(base))
    runpy.run_path(str(base/'pubmed_collect.py'),run_name='__main__')
