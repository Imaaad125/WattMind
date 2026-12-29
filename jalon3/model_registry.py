"""Read-only Cloud release feed and transactional Fog activation for EXP003."""
import argparse
import hashlib
import json
import math
import os
import sqlite3
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parent
FEATURES = ['vrms_v','irms_a','power_w','temp_c'] + [
    f'{key}_{suffix}' for key in ('power_w','temp_c','vrms_v')
    for suffix in ('delta','change5','change30')]
LIMIT = 4_000_000


def encode(value):
    return json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()


def finite(n):
    return type(n) in (int,float) and math.isfinite(n)


def validate(release):
    rev = release['revision']
    if type(rev) != int or not 1 <= rev <= 0xffffffff or release['model_id'] != 'EXP003':
        raise ValueError('invalid model identity or revision')
    model = release['model']
    data = encode(model)
    if len(data)>LIMIT or hashlib.sha256(data).hexdigest()!=release['sha256']:
        raise ValueError('invalid model digest or size')
    if model['features']!=FEATURES or not finite(model['threshold']) or not 0<=model['threshold']<=1:
        raise ValueError('invalid feature order or cutoff')
    trees=model['trees']
    if not isinstance(trees,list) or not 1<=len(trees)<=128:
        raise ValueError('invalid forest')
    for tree in trees:
        if not isinstance(tree,list) or not 1<=len(tree)<=65535:
            raise ValueError('invalid tree')
        for i,(f,t,left,right,p) in enumerate(tree):
            if type(f)!=int or not finite(t) or not finite(p) or not 0<=p<=1:
                raise ValueError('invalid node')
            if f==-2 and left==right==-1: continue
            if not (0<=f<len(FEATURES) and all(type(c)==int and i<c<len(tree) for c in (left,right))):
                raise ValueError('invalid tree edge')
    return data


def envelope(model,revision):
    return dict(model_id='EXP003',revision=revision,sha256=hashlib.sha256(encode(model)).hexdigest(),model=model)


def cloud_release():
    path=os.getenv('WATTMIND_RELEASE_FILE')
    release=json.loads(Path(path).read_bytes()) if path else envelope(json.loads((ROOT/'temporal.json').read_bytes()),1)
    validate(release)
    return release


def activate(dbpath,release):
    data=validate(release)
    with sqlite3.connect(dbpath) as db:
        db.execute('CREATE TABLE IF NOT EXISTS releases(rev INTEGER PRIMARY KEY,digest TEXT NOT NULL,model BLOB NOT NULL)')
        db.execute('BEGIN IMMEDIATE')
        last=db.execute('SELECT rev,digest FROM releases ORDER BY rev DESC LIMIT 1').fetchone()
        if last and last==(release['revision'],release['sha256']): return 'already active'
        if last and release['revision']<=last[0]: raise ValueError('revision conflict or downgrade')
        db.execute('INSERT INTO releases VALUES(?,?,?)',(release['revision'],release['sha256'],data))
    return 'activated'


@lru_cache(maxsize=2)
def cached(path,rev,digest):
    with sqlite3.connect(path) as db:
        data=db.execute('SELECT model FROM releases WHERE rev=? AND digest=?',(rev,digest)).fetchone()[0]
    return json.loads(data)


def active(path):
    with sqlite3.connect(Path(path).resolve().as_uri()+'?mode=ro',uri=True) as db:
        rev,digest=db.execute('SELECT rev,digest FROM releases ORDER BY rev DESC LIMIT 1').fetchone()
    return cached(path,rev,digest)


def parameters(value):
    rev=value.get('model_rev')
    limit=value.get('power_limit_w')
    if type(rev)!=int or not 1<=rev<=0xffffffff or not finite(limit) or not 100<=limit<=4680:
        raise ValueError('invalid parameter revision or power limit')
    return dict(model_rev=rev,power_limit_w=limit)


def fetch(url):
    parsed=urlsplit(url)
    if parsed.scheme!='https' and not (parsed.scheme=='http' and parsed.hostname in ('127.0.0.1','localhost','::1')):
        raise ValueError('use HTTPS outside loopback')
    with urlopen(url,timeout=10) as response:
        if response.url!=url: raise ValueError('unexpected registry redirect')
        data=response.read(LIMIT+1)
    if len(data)>LIMIT: raise ValueError('release too large')
    return json.loads(data)


def pull(url,path):
    return activate(path,fetch(url))


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('url');parser.add_argument('database')
    args=parser.parse_args()
    print(pull(args.url,args.database))
