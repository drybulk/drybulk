"""Exact integer/rational checks of one-coordinate time reversal, stdlib only."""
from fractions import Fraction as F
from itertools import product
from math import lcm

S = list(product((-1, 1), repeat=3))
I = (1,) * 8
SIG = [tuple(s[i] for s in S) for i in range(3)]
NAMES = "XYC"

def matrix(lam, rho, theta):
    P = []
    for x,y,c in S:
        row = []
        for u,v,d in S:
            a,b = x*u,y*v
            row.append((1+rho*c*d)*(1+lam*(a+b)+(lam+theta*c)*a*b)/8)
        P.append(row)
    assert all(sum(r)==1 and min(r)>=0 for r in P)
    assert all(sum(r)==1 for r in zip(*P))
    den = lcm(*(v.denominator for r in P for v in r))
    return [[int(v*den) for v in r] for r in P],den

def trans(p):
    return list(map(list,zip(*p)))

def step(v,p):
    return tuple(sum(a*b for a,b in zip(v,col)) for col in zip(*p))

def moment(p,d,word):
    v = I
    for t,letter in enumerate(word):
        if t:
            v=step(v,p)
        sig = I if letter=="-" else SIG[NAMES.index(letter)]
        v=tuple(a*b for a,b in zip(v,sig))
    return F(sum(v), 8*d**(len(word)-1))

def exact_moment_audit(p,rev,alphabet,horizon):
    counts=[0]*horizon
    def visit(v,w,t):
        if t:
            v,w=step(v,p),step(w,rev)
        for sig in alphabet:
            a=tuple(i*j for i,j in zip(v,sig))
            b=tuple(i*j for i,j in zip(w,sig))
            assert sum(a)==sum(b)
            counts[t]+=1
            if t+1<horizon:
                visit(a,b,t+1)
    visit(I,I,0)
    return sum(counts)

def optimal_tv(p,rev,d,T):
    """Exact Bellman recursion: optimize the next coordinate per transcript."""
    def search(v,w,t):
        if t==T:
            return abs(sum(v)-sum(w))
        if t:
            v,w=step(v,p),step(w,rev)
        best=0
        for sig in SIG:
            val=0
            for obs in (-1,1):
                a=tuple(x if s==obs else 0 for x,s in zip(v,sig))
                b=tuple(x if s==obs else 0 for x,s in zip(w,sig))
                val+=search(a,b,t+1)
            best=max(best,val)
        return best
    return F(search(I,I,0),16*d**(T-1))

for lam in (F(1,16),F(1,64)):
    theta=1-2*lam
    for rho in (F(0),F(1,10),lam,F(1,2),F(9,10),F(1)):
        p,d=matrix(lam,rho,theta)
        rev=trans(p)
        # Fixed protocols with no C: every partial product is reversible.
        xy=exact_moment_audit(p,rev,[I,*SIG[:2]],7)
        # For iid or frozen catalyst, check every observation word + subword.
        allwords=exact_moment_audit(p,rev,[I,*SIG],7) if rho in (0,1) else 0
        assert optimal_tv(p,rev,d,4)==0
        delta0=lam**2*theta*rho**2*(1-rho)
        delta1=lam**3*theta*rho*(1-rho)
        assert moment(p,d,"CXYXY")-moment(rev,d,"CXYXY")==delta0
        assert moment(p,d,"XCYXY")-moment(rev,d,"XCYXY")==delta1
        expected=max(delta0,delta1)/2
        fixed=max(abs(moment(p,d,w)-moment(rev,d,w))/2
                  for w in map(''.join,product(NAMES,repeat=5)))
        opt=optimal_tv(p,rev,d,5)
        assert opt==expected==fixed
        if rho==0:
            p0,d0=matrix(lam,rho,F(0))
            assert moment(p,d,"XYCXY")-moment(p0,d0,"XYCXY")==theta*lam**3
            assert p!=rev
        if rho==1:
            assert p==rev
        print(f"lambda={str(lam):>4} rho={str(rho):>5}  XY words={xy:4d}  all words={allwords:5d}  TV4=0  TV5={float(opt):.10g}  exact PASS")
print("All checks passed; finite enumeration illustrates, not replaces, the proof.")
