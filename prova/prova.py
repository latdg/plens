import json,os,numpy as np,torch,torchaudio,time
from pyannote.audio import Model
from scipy.cluster.hierarchy import linkage,fcluster
torch.set_num_threads(4)
m=Model.from_pretrained("pyannote/wespeaker-voxceleb-resnet34-LM",use_auth_token=os.environ["HF_TOKEN"]).eval()
def emb(W):
    with torch.inference_mode(): e=m(torch.stack(W)[:,None,:]).numpy()
    return e/np.linalg.norm(e,axis=1,keepdims=True)
L=3*16000
def finestres(w,a,b,pas=1.5):
    r=[]
    while a+3<=b: r.append(a); a+=pas
    X=[w[int(t*16000):int(t*16000)+L] for t in r]
    k=[i for i,x in enumerate(X) if len(x)==L and x.pow(2).mean().sqrt()>0.004]
    if not k: return [],np.zeros((0,256))
    return [r[i] for i in k],np.concatenate([emb([X[i] for i in k[j:j+64]]) for j in range(0,len(k),64)])
nov=torchaudio.load("nov.wav")[0][0]; feb=torchaudio.load("feb.wav")[0][0]
T=json.load(open("prova/ix.json"))["transcripcio"]
per={}; seg=[]
for i,t in enumerate(T):
    fi=T[i+1]["s"] if i+1<len(T) else len(nov)/16000
    ts,E=finestres(nov,t["s"]+.3,min(fi,t["s"]+len(t["text"].split())/1.8+3))
    if len(E): per.setdefault(t["qui"],[]).append(E); seg.append((t["s"],t["qui"],E.mean(0),len(E)))
C={}
for q,l in per.items():
    E=np.concatenate(l); c=E.mean(0); c/=np.linalg.norm(c)
    k=E@c>np.quantile(E@c,.3); c=E[k].mean(0); C[q]=c/np.linalg.norm(c)
noms=list(C); M=np.stack([C[n] for n in noms])
print("ENTRE VEUS"); print(noms); print(np.round(M@M.T,2))
print("CADA INTERVENCIÓ (nov)")
for s,q,e,n in seg:
    if n>=3: v=M@(e/np.linalg.norm(e)); o=np.argsort(-v)[:3]; print(s,q,n,[(noms[j],round(float(v[j]),2)) for j in o])
print("FEBRER",len(feb)/16000)
ts,E=finestres(feb,0,len(feb)/16000)
# suavitzat i grups propis del febrer
g=fcluster(linkage(E,"average",metric="cosine"),t=.62,criterion="distance")
print("grups:"); G={}
for k in np.unique(g):
    if (g==k).sum()<8: continue
    c=E[g==k].mean(0); c/=np.linalg.norm(c); G[k]=c; print(k,(g==k).sum(),"finestres; inici",[round(ts[i]) for i in np.where(g==k)[0][:5]],{noms[j]:round(float(M[j]@c),2) for j in range(len(noms))})
from faster_whisper import WhisperModel
w=WhisperModel("large-v3-turbo",device="cpu",compute_type="int8",cpu_threads=4)
tr=[]; i=0
while i<len(ts):
    j=i
    while j+1<len(ts) and g[j+1]==g[i] and ts[j+1]-ts[j]<4: j+=1
    tr.append((g[i],ts[i],ts[j]+3)); i=j+1
alc=max(G,key=lambda k:float(G[k]@C["Josep Sala Leal"])); fet={}
t0=time.time()
for k,a,b in tr:
    if k==alc or k not in G or b-a<6 or fet.get(k,0)>150 or time.time()-t0>1500: continue
    fet[k]=fet.get(k,0)+min(b-a,25)
    s,_=w.transcribe(feb[int(a*16000):int(min(b,a+25)*16000)].numpy(),language="ca",beam_size=2)
    print("[%d] %d-%d: %s"%(k,a,b,"".join(x.text for x in s)),flush=True)
