"""Client HTTP du serveur Pocket TTS (multipart, réponse WAV streamée)."""
from __future__ import annotations

import http.client
import uuid
from typing import Iterator


def stream_pcm(text: str, port: int = 8766, timeout: float = 120.0) -> Iterator[bytes]:
    """Envoie ``text`` au serveur local et produit des octets PCM 16 bits mono 24 kHz."""
    boundary = "----chuchoteur" + uuid.uuid4().hex
    body = (
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="text"\r\n\r\n'
        f"{text}\r\n"
        f"--{boundary}--\r\n"
    ).encode("utf-8")
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=timeout)
    try:
        conn.request(
            "POST",
            "/tts",
            body=body,
            headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
        )
        resp = conn.getresponse()
        if resp.status != 200:
            raise RuntimeError(f"Pocket TTS a répondu {resp.status}")
        header_done = False
        buf = b""
        while True:
            chunk = resp.read(8192)
            if not chunk:
                return
            if not header_done:
                buf += chunk
                if b"data" not in buf:
                    continue
                header_done = True
                chunk = buf[buf.index(b"data") + 8:]
            if chunk:
                yield chunk
    finally:
        conn.close()
