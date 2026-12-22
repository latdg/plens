import sys,os,requests,time
u,d=sys.argv[1:]; H={"User-Agent":"Mozilla/5.0 (compatible; LaTdG-plens; +https://laguait.cat/latdg)"}
total=None
for i in range(12):
    ja=os.path.getsize(d) if os.path.exists(d) else 0
    if total and ja>=total: break
    try:
        with requests.get(u,headers=dict(H,**({"Range":"bytes=%d-"%ja} if ja else {})),stream=True,timeout=60) as r:
            print(i,r.status_code,ja,r.headers.get("content-length"),flush=True); r.raise_for_status()
            if r.status_code==200: ja=0
            total=ja+int(r.headers["content-length"])
            with open(d,"ab" if ja else "wb") as f:
                for t in r.iter_content(1<<18): f.write(t)
    except requests.HTTPError: raise
    except Exception as e: print("tall:",type(e).__name__,flush=True); time.sleep(5)
assert os.path.getsize(d)==total
