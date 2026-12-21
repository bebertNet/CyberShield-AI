"""Run numbered notebooks in order and retain the executed copies privately."""
from __future__ import annotations
import argparse
from pathlib import Path
from .verify_project import ROOT, find_notebook, verify

def main() -> int:
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--steps",type=int,nargs="+",default=[1,2,3,4,5],choices=range(1,6))
    p.add_argument("--timeout",type=int,default=1800,help="Per-cell time limit in seconds")
    p.add_argument("--kernel",default="python3",help="Jupyter kernel name")
    p.add_argument("--list",action="store_true",help="Check notebook paths without execution")
    args=p.parse_args()
    try:
        if args.steps!=sorted(set(args.steps)): raise ValueError("Use distinct steps in increasing order.")
        paths=[find_notebook(ROOT,i) for i in args.steps]
        for path in paths: print(path.relative_to(ROOT))
        if args.list: return 0
        verify(ROOT,"inputs")
        import nbformat
        from nbclient import NotebookClient
        out=ROOT/"reports"/"local_executed"
        out.mkdir(parents=True,exist_ok=True)
        for path in paths:
            print(f"Running {path.name} ...",flush=True)
            nb=nbformat.read(path,as_version=4)
            client=NotebookClient(nb,kernel_name=args.kernel,timeout=args.timeout,
                                  resources={"metadata":{"path":str(path.parent)}},allow_errors=False)
            client.execute()
            nbformat.write(nb,out/path.name)
            print(f"Saved executed copy: {(out/path.name).relative_to(ROOT)}",flush=True)
    except (ValueError,OSError,ImportError) as exc:
        print(f"FAIL: {exc}"); return 1
    return 0
if __name__=="__main__": raise SystemExit(main())
