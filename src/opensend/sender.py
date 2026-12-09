"""connects to reciever ticket and sends files to it."""
from pathlib import Path
import iroh
from .protocol import ALPN, CHUNK, encode_header, init_runtime, preset

async def send_files(ticket:str, files, relay=True, on_progress=lambda n, d, t: None):
    init_runtime()
    ep = await iroh.Endpoint.bind(iroh.EndpointOptions(preset=preset(relay)))
    addr = iroh.EndpointTicket.from_string(ticket.strip()).endpoint_addr()
    conn = await ep.connect(addr, ALPN)
    for p in map(Path, files):
        size = p.stat().st_size
        bi = await conn.open_bi()
        tx, rx = bi.send(), bi.recv()
        await tx.write_all(encode_header(p.name, size))
        done = 0
        on_progress(p.name, 0, size)
        with open(p, "rb") as f:
            while chunk := f.read(CHUNK):
                await tx.write_all(chunk)
                done += len(chunk)
                on_progress(p.name, done, size)
            await tx.finish()
            await rx.read_exact(2)
    conn.close(0, b"done")
    await ep.close()