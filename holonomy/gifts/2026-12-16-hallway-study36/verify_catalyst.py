"""Stdlib audit of the exact Study 36.3 model, independent of the original script."""
import itertools, math, random, collections
states=list(itertools.product((-1,1),repeat=3))
def matrix(lam,rho,alt=True):
    theta=(1-2*lam) if alt else 0
    return [[(1+rho*c*d)/2*((1-lam)/4+lam*(x==u and y==v)+theta*c*x*y*u*v/4)
             for u,v,d in states] for x,y,c in states]
def update(dist,P,bit,value):
    p=sum(w for w,s in zip(dist,states) if s[bit]==value)
    post=[w/p if s[bit]==value else 0 for w,s in zip(dist,states)]
    return p,post,[sum(post[i]*P[i][j] for i in range(8)) for j in range(8)]
def bias(post):
    return max(abs(sum(w*s[0]*s[1] for w,s in zip(post,states) if s[2]==c))/p
        for c in (-1,1) if (p:=sum(w for w,s in zip(post,states) if s[2]==c))>0)
def exact_histories(lam,rho,T):
    Pe,P0=matrix(lam,rho),matrix(lam,rho,False);counts=0;maxb=0;maxdiff=0;maxc=0;maxk=0
    eta=2*rho/(1+rho*rho)
    contraction=(lam+(1-2*lam)*eta)/(1-lam)**2
    error=lam*(2+lam)/(1-lam)**2
    assert contraction<1
    bbound=error/(1-contraction)+2*lam/(1-lam)
    def visit(e,z,n):
        nonlocal counts,maxb,maxdiff,maxc,maxk
        if not n:return 0.
        best=0.
        for bit in range(3):
            ex=0.
            for val in (-1,1):
                pe,ep,ee=update(e,Pe,bit,val);p0,zp,zz=update(z,P0,bit,val)
                counts+=1;maxb=max(maxb,bias(ep));maxdiff=max(maxdiff,abs(pe-p0))
                assert bias(ep)<=bbound+1e-12
                dc=abs(sum(w for w,s in zip(ep,states) if s[2]==1)-sum(w for w,s in zip(zp,states) if s[2]==1))
                maxc=max(maxc,dc)
                ex+=pe*(math.log(pe/p0)+visit(ee,zz,n-1))
            best=max(best,ex)
        return best
    kl=visit([1/8]*8,[1/8]*8,T)
    print(f'fast rho={rho:.2f} lambda={lam:.4f}: histories={counts} maxB/lambda={maxb/lam:.5f}, maxPredDiff/lambda^2={maxdiff/lam**2:.5f}, maxCdiff/lambda^2={maxc/lam**2:.5f}, adaptive_KL/(T lambda^4)={kl/(T*lam**4):.5f} iid_scale={kl/(T*lam**6):.5f}')
def witness_expect(P,reads):
    # E[product of selected signs], use uniform stationary start
    v=[1/8]*8
    for i,b in enumerate(reads):
        if b is not None:v=[w*s[b] for w,s in zip(v,states)]
        if i+1<len(reads):v=[sum(v[k]*P[k][j] for k in range(8)) for j in range(8)]
    return sum(v)
def verify_fast_witness():
    for rho in (0,.1,.2,.5,.9):
        lam=.02;theta=1-2*lam;reads=[2,0,1,0,1]
        a=witness_expect(matrix(lam,rho),reads); b=witness_expect(matrix(lam,rho,False),reads)
        expected=theta*lam**2*rho**2
        assert abs(a-b-expected)<1e-14
        print(f'5-tick witness rho={rho:.1f}: difference={a-b:.8g}, predicted={expected:.8g}')
def verify_iid_witness():
    for lam in (.04,.02,.01,.005):
        reads=[0,1,2,0,1]
        a=witness_expect(matrix(lam,0),reads);b=witness_expect(matrix(lam,0,False),reads)
        expected=(1-2*lam)*lam**3
        assert abs(a-b-expected)<1e-14
        print(f'iid 5-tick witness lambda={lam:.3f}: difference={a-b:.8g}, predicted={expected:.8g}')
def slow_epoch(lam,rho,n):
    # Exact transfer-matrix product for each pair given stationary start.
    P=matrix(lam,rho);P0=matrix(lam,rho,False)
    e=e0=0.
    for i,j in itertools.combinations(range(n),2):
        reads=[None]*(2*n+1);reads[0]=2
        for k in (i,j):reads[2*k+1]=0;reads[2*k+2]=1
        e+=witness_expect(P,reads);e0+=witness_expect(P0,reads)
    print(f'slow rho={rho:.6f} lambda={lam:.6f}, n={n}: E1 F={e:.8f}, E0 F={e0:.3g}')
    assert e>0 and abs(e0)<1e-12
def exact_walsh_words():
    # Independent combinatorial check for overlapping/nested fixed target witness.
    lam=.17;theta=.56;count=0;err=0
    for d in range(2,6):
        masks=[m for m in range(1,1<<d) if m.bit_count()>=2]
        for a,b in itertools.permutations(masks,2):
            word=[1<<i for i in range(d) if a>>i&1]+[1<<i for i in range(d) if b>>i&1]
            coeff={0:1.}
            for i,bit in enumerate(reversed(word)):
                nxt=collections.defaultdict(float)
                for s,x in coeff.items():
                    if i==0:nxt[s^bit]+=x
                    else:
                        nxt[s^bit]+=x*(lam if s else 1.)
                        if s==b:nxt[a^bit]+=theta*x
                coeff=nxt
            exp=theta*lam**(len(word)-2)
            err=max(err,abs(coeff.get(0,0)-exp));count+=1
    assert err<1e-14
    print(f'Fixed-target Walsh witnesses: {count} ordered A,B pairs, max error={err:.3g}')
if __name__=='__main__':
    exact_walsh_words()
    for rho in (.0,.2,.6,.9):
        for lam in ((.001,.0005) if rho>.8 else (.01,.005)):exact_histories(lam,rho,5)
    verify_fast_witness()
    verify_iid_witness()
    for lam in (.01,.005,.0025):slow_epoch(lam,1-lam,max(2,int(.04/lam)))
