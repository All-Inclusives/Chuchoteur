import urllib.request, uuid, time
text="Le petit renard traverse la foret en silence."
b="----x"+uuid.uuid4().hex
body=(f"--{b}\r\nContent-Disposition: form-data; name=\"text\"\r\n\r\n{text}\r\n--{b}--\r\n").encode()
req=urllib.request.Request("http://127.0.0.1:8767/tts",data=body,headers={"Content-Type":f"multipart/form-data; boundary={b}"})
t0=time.time(); r=urllib.request.urlopen(req,timeout=120); first=r.read(8192); t1=time.time(); rest=r.read(); t2=time.time()
print(f"TTFB={t1-t0:.2f}s total={t2-t0:.2f}s audio={(len(first)+len(rest)-44)/48000:.2f}s")
