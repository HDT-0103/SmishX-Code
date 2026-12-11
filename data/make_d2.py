"""Export a deterministic D2 from the local ViGuard snapshot. No network."""
import argparse
import csv
import hashlib
import re
import random
import unicodedata
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CLASSES = {'0': 'safe', '1': 'advertisement', '2': 'scam'}
FIELDS = 'id SMS label if_URL if_phone source collected_date annotator_1 annotator_2 notes'.split()
URL = re.compile(r'(?i)(?:https?://|www\.)[^\s<>\[\]]+|\b(?:[a-z0-9](?:[a-z0-9-]*[a-z0-9])?\.)+(?:vn|com|net|org|io|ly|me|info|xyz|top|site|online|app|link|co|cc|biz|shop|live|icu|vip|web|cloud|dev|pro|click|in|uk|us|asia|store|space|gov|edu|world|today|pw|fun|life|vip|ai|id|ru|cn|tv|ws|mobi|support|help|services|news)(?:/[^\s<>\[\]]*)?(?![\w-])')
PHONE = re.compile(r'(?<!\w)(?:\+?84|0)(?:[ .-]?\d){9,10}(?!\d)')
HOTLINE = re.compile(r'(?<!\d)(?:1900|1800)[ .-]?\d{4,6}(?!\d)')
EMAIL = re.compile(r'(?i)\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b')
OTP = re.compile(r'(?i)(\b(?:otp|mã xác thực|ma xac thuc|mã xác nhận|ma xac nhan|verification code|mã bảo mật|ma bao mat|passcode)\b[^\d\n]{0,45})(\d{4,8})(?!\d)')
ACCOUNT = re.compile(r'(?i)(\b(?:số tài khoản|so tai khoan|stk|số thẻ|so the|số tk|so tk|bank account)\b[^\d\n]{0,20})(\d{6,19})(?!\d)')
NAME = re.compile(r'(?i)((?:kính gửi|kinh gui|dear|chào|chao)\s+(?:(?:ông|bà|anh|chị|mr\.?|ms\.?)\s+)?)([A-ZÀ-Ỹ][A-ZÀ-Ỹa-zà-ỹ]+(?: [A-ZÀ-Ỹ][A-ZÀ-Ỹa-zà-ỹ]+){1,3})(?=[,:])')
def read(path):
    with Path(path).open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))
def key(s):
    return 'sms_'+hashlib.sha1(' '.join(unicodedata.normalize('NFC',s).lower().split()).encode()).hexdigest()[:12]
def norm(s):
    s=URL.sub(' URL ',s.lower())
    s=re.sub(r'\[url\]', ' URL ',s,flags=re.I)
    s=re.sub(r'\[phone\]|\[otp\]|\[account\]', '0',s,flags=re.I)
    return ' '.join(re.sub(r'\d+', '0', s).split())
def redact(s):
    # Protect URLs from all redaction passes; never retrieve them.
    def part(t):
        t=EMAIL.sub('[EMAIL]',t)
        t=PHONE.sub(lambda m: m[0] if HOTLINE.fullmatch(m[0]) else '[PHONE]',t)
        t=OTP.sub(r'\1[OTP]',t)
        t=ACCOUNT.sub(r'\1[ACCOUNT]',t)
        t=t.replace('[BANK_ACC]','[ACCOUNT]')
        t=re.sub(r'(?i)(\b(?:stk|số tài khoản|so tai khoan|số thẻ|so the)\s*(?:là|la|:)?\s*)\[NUMBER\]',r'\1[ACCOUNT]',t)
        t=re.sub(r'(?i)(\b(?:otp|mã xác thực|ma xac thuc)\b[^\n]{0,70}?)\[NUMBER\]',r'\1[OTP]',t)
        t=re.sub(r'(?i)(\bchủ (?:TK|tài khoản)\s+)([\w]+(?: [\w]+){0,3})(?=[.,;]|$)',r'\1[NAME]',t)
        # Source is already anonymized. Names are reviewed separately in the snapshot.
        return t
    return ''.join(part(s[a:b]) if not is_url else s[a:b] for a,b,is_url in segments(s))
def segments(s):
    pos=0
    for m in URL.finditer(s):
        if m.start() and s[m.start()-1]=='@': continue
        yield pos,m.start(),False
        yield m.start(),m.end(),True
        pos=m.end()
    yield pos,len(s),False
def main():
    p=argparse.ArgumentParser()
    p.add_argument('--input',type=Path,default=ROOT/'data/interim/sms_candidates_1350.csv')
    p.add_argument('--raw',type=Path,default=ROOT/'data/raw/01_vietnamese_sms_dataset/full_dataset.csv')
    p.add_argument('--splits',type=Path,default=ROOT/'data/processed/splits/sms_candidates_1350_v3__verified')
    p.add_argument('--out',type=Path,default=Path('D2_dataset.csv'))
    a=p.parse_args()
    raw={}
    for r in read(a.raw): raw.setdefault(key(r['message']),r)
    splits={r['message_id']:sp for sp in ('train','test') for r in read(a.splits/f'{sp}.csv')}
    counts=Counter(); pool=[]; exact=set(); templates=set()
    candidates=read(a.input)
    for r in sorted(candidates,key=lambda r:r['message_id']):
        label=CLASSES.get(r['label_verified'])
        if not label or r.get('exclude','').lower()=='true': counts['unclear']+=1; continue
        orig=raw[r['message_id']]
        s=orig['message']
        if len(re.sub(r'\W','',s))<5: counts['empty_or_short']+=1; continue
        if r['data_origin']!='native_vi_sms' or r['is_translated']!='0': counts['non_vi']+=1; continue
        if s in exact: counts['exact']+=1; continue
        exact.add(s)
        clean=redact(s)
        k=norm(clean)
        if k in templates: counts['template']+=1; continue
        templates.add(k)
        date=orig['date']
        m=re.fullmatch(r'(\d{2})/(\d{2})/(\d{4})',date)
        date=f'{m[3]}-{m[2]}-{m[1]}' if m else ''
        phone=bool(PHONE.search(clean) or HOTLINE.search(clean) or '[PHONE]' in clean or r['has_phone_original']=='1')
        pool.append(dict(SMS=clean,label=label,if_URL=int(bool(URL.search(clean))),if_phone=int(phone),source='vietnamese_sms_phishing_dataset',collected_date=date,annotator_1=label,annotator_2='',notes=f"split={splits[r['message_id']]}; upstream_split={r['original_split']}; source_id={orig['message_id']}; verified_id={r['message_id']}; upstream_label={orig['label']}",changed=clean!=s))
    rng=random.Random(42); chosen=[]
    for label in CLASSES.values():
        with_url=[r for r in pool if r['label']==label and r['if_URL']]
        without=[r for r in pool if r['label']==label and not r['if_URL']]
        rng.shuffle(with_url); rng.shuffle(without)
        n=min(50,len(with_url)); m=min(100-n,len(without)); n=min(100-m,len(with_url))
        assert n+m==100,(label,n,m)
        chosen.extend(with_url[:n]+without[:m])
        print('Pool',label,len(with_url),len(without))
    rng.shuffle(chosen)
    with a.out.open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=FIELDS,extrasaction='ignore',lineterminator='\n'); w.writeheader()
        for i,r in enumerate(chosen,1): w.writerow(dict(r,id=f'VN{i:03}'))
    rows=read(a.out)
    assert len(rows)==300 and list(rows[0])==FIELDS
    assert [r['id'] for r in rows]==[f'VN{i:03}' for i in range(1,301)]
    assert set(r['label'] for r in rows)==set(CLASSES.values())
    assert all(r[c] in ('0','1') for r in rows for c in ('if_URL','if_phone'))
    assert len({norm(r['SMS']) for r in rows})==300
    remaining=[r['id'] for r in rows if PHONE.search(URL.sub('',r['SMS']))]
    assert not remaining,remaining
    print('Excluded:',dict(counts),'pool:',len(pool))
    print('Label × URL:',dict(Counter((r['label'],r['if_URL']) for r in rows)))
    print('Phones:',sum(int(r['if_phone']) for r in rows),'redacted:',sum(r['changed'] for r in chosen))
    print('SHA256:',hashlib.sha256(a.out.read_bytes()).hexdigest())
if __name__=='__main__': main()
