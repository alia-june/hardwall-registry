"""Provisional bounded JSON ingress, not a security sandbox."""
import os,stat,json,math
class Rejected(ValueError): pass
def require(ok,msg):
    if not ok: raise Rejected(msg)
def load(path, max_bytes=2097152, **kw):
    fd=os.open(path,os.O_RDONLY|os.O_NONBLOCK|os.O_NOFOLLOW)
    try:
        before=os.fstat(fd); require(stat.S_ISREG(before.st_mode),'not regular'); require(before.st_size<=max_bytes,'size')
        with os.fdopen(fd,'rb',closefd=False) as f: data=f.read(max_bytes+1)
        after=os.fstat(fd)
        require((before.st_size,before.st_mtime_ns,before.st_ctime_ns)==(after.st_size,after.st_mtime_ns,after.st_ctime_ns) and len(data)==before.st_size,'observed change')
    finally: os.close(fd)
    return decode(data,max_bytes=max_bytes,**kw)
def decode(data,max_bytes=2097152,max_depth=48,max_tokens=100000):
    require(type(data) is bytes and len(data)<=max_bytes,'size'); d=t=0; quoted=escaped=False
    for c in data:
        if quoted:
            if escaped: escaped=False
            elif c==92: escaped=True
            elif c==34: quoted=False
        elif c==34: quoted=True; t+=1
        elif c in (91,123): d+=1; t+=1; require(d<=max_depth,'depth')
        elif c in (93,125): d-=1; require(d>=0,'unbalanced')
        elif c in (44,58): t+=1
        require(t<=max_tokens,'tokens')
    require(d==0 and not quoted,'incomplete')
    def pairs(items):
        out={}
        for k,v in items: require(k not in out,'duplicate'); out[k]=v
        return out
    def bad(s): raise Rejected('constant')
    def number(s,fn):
        require(len(s)<=128,'numeric length'); n=fn(s); require(fn is int or math.isfinite(n),'nonfinite'); return n
    try: return json.loads(data.decode('utf8'),object_pairs_hook=pairs,parse_constant=bad,parse_int=lambda s:number(s,int),parse_float=lambda s:number(s,float))
    except (ValueError,RecursionError) as e: raise Rejected(str(e)) from e
def graph_gate(edges,max_vertices=256,max_edges=4096,max_work=1000000):
    require(type(edges) is list and len(edges)<=max_edges,'edges'); vs=set()
    for e in edges:
        require(type(e) is list and len(e)==2 and all(type(x) is str and 0<len(x)<=128 for x in e),'edge shape'); vs.update(e); require(len(vs)<=max_vertices,'vertices')
    require(len(vs)*(len(vs)+len(edges))<=max_work,'work'); return edges
