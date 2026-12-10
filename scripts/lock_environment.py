"""Pin installed project dependency closure, excluding unrelated packages."""
import re
from importlib.metadata import distribution
from pathlib import Path
from packaging.requirements import Requirement


def main():
    root=Path(__file__).resolve().parents[1];queue=[]
    for name in ('requirements-lab.txt','requirements-dev.txt'):
        for line in (root/name).read_text().splitlines():
            if line and not line.startswith(('#','-')):queue.append(Requirement(line).name)
    found={}
    while queue:
        name=queue.pop();key=re.sub('[-_.]+','-',name).lower()
        if key in found:continue
        dist=distribution(name);found[key]=dist.version
        for entry in dist.requires or []:
            req=Requirement(entry)
            if req.marker is None or req.marker.evaluate({'extra':''}):queue.append(req.name)
    text='# Project dependency closure, Python 3.14.5/Windows; scripts/lock_environment.py\n'
    text+='\n'.join(f'{k}=={v}' for k,v in sorted(found.items()))+'\n'
    (root/'requirements-lock.txt').write_text(text,encoding='utf-8')
    print(f'Pinned {len(found)} project packages; unrelated environment inventory excluded.')


if __name__=='__main__':main()
