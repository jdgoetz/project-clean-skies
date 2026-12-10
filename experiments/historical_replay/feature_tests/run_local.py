"""Create a local replay environment and run feature fitting, evaluation and reporting."""
import argparse
import ctypes
import os
from pathlib import Path
import subprocess
import sys
import time
import venv

ROOT=Path(__file__).resolve().parent.parent
def available_gib():
    if os.name=='nt':
        class MemoryStatus(ctypes.Structure):
            _fields_=[('length',ctypes.c_ulong),('load',ctypes.c_ulong)]+[(name,ctypes.c_ulonglong) for name in
                      ('total','available','total_page','available_page','total_virtual','available_virtual','available_extended')]
        status=MemoryStatus();status.length=ctypes.sizeof(status)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
            return status.available/2**30
    if Path('/proc/meminfo').exists():
        line=next(s for s in Path('/proc/meminfo').read_text().splitlines() if s.startswith('MemAvailable:'))
        return int(line.split()[1])/2**20
    return None

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--workers',type=int,help='Maximum model fits to run in parallel.')
    parser.add_argument('--threads',type=int,help='CPU threads per fit.')
    parser.add_argument('--show-config',action='store_true',help='Print planned resource settings and exit.')
    args=parser.parse_args()
    cpus=os.cpu_count() or 1
    memory=available_gib()
    usable=max(1,cpus-2)
    ram_workers=max(1,int((memory-2)/3)) if memory is not None else 2
    workers=args.workers if args.workers is not None else min(9,ram_workers,max(1,usable//3))
    if workers<1:parser.error('--workers must be positive')
    threads=args.threads if args.threads is not None else min(6,max(1,usable//workers))
    if threads<1:parser.error('--threads must be positive')
    ram=f'{memory:.1f} GiB available' if memory is not None else 'available RAM unknown'
    print(f'{cpus} logical CPUs, {ram}. Using up to {workers} concurrent model fits, {threads} threads per fit.',flush=True)
    if args.show_config:return
    if sys.version_info[:2]!=(3,12):parser.error('Use Python 3.12 for these saved scikit-learn estimators.')
    if not (ROOT/'feature_tests/prepared_training.parquet').is_file():
        parser.error('Extract the complete local data bundle before starting the launcher.')
    vdir=ROOT/'.feature-venv'
    python=vdir/('Scripts/python.exe' if os.name=='nt' else 'bin/python')
    if not python.is_file():venv.EnvBuilder(with_pip=True).create(vdir)
    env=dict(os.environ,PYTHONPATH=os.pathsep.join(str(ROOT/p) for p in ('.','cb2024','lead2024')),
             FEATURE_WORKERS=str(workers),OMP_NUM_THREADS=str(threads),OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',
             CLEAN_SKIES_TIMING_DATA=str(ROOT/'experiment_notebooks/data'))
    def run(*cmd):subprocess.run([str(python),*cmd],cwd=ROOT,env=env,check=True)
    run('-m','pip','install','--disable-pip-version-check','-r','feature_tests/local-requirements.txt')
    for step in ('fit','evaluate','report'):
        start=time.perf_counter()
        run('-u','feature_tests/'+step+'.py')
        print(f'{step} finished in {time.perf_counter()-start:.1f} seconds.',flush=True)
    print('Results:',ROOT/'feature_tests/RESULTS.md',flush=True)
if __name__=='__main__':main()
