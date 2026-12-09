"""code for listening for incoming files and saving them."""
import asyncio
import logging
from pathlib import Path

import iroh

from .protocol import ALPN, CHUNK, init_runtime, preset, read_header

log = logging.getLogger(__name__)


def _unique_path(dest: Path, name: str) -> Path:
    path, n = dest / name, 1
    while path.exists():
        path = dest / f"{Path(name).stem} ({n}){Path(name).suffix}"
        n += 1
    return path


async def _bind(config_dir: Path, relay: bool):
    key_file = config_dir / "key"
    opts = dict(preset=preset(relay), alpns=[ALPN])
    if key_file.exists():
        opts["secret_key"] = key_file.read_bytes()
    ep = await iroh.Endpoint.bind(iroh.EndpointOptions(**opts))
    config_dir.mkdir(parents=True, exist_ok=True)
    key_file.write_bytes(bytes(ep.secret_key().to_bytes()))
    key_file.chmod(0o600)
    return ep


async def _handle(incoming, dest: Path, on_progress):
    try:
        conn = await (await incoming.accept()).connect()
        while True: 
            bi = await conn.accept_bi()
            rx, tx = bi.recv(), bi.send()
            name, size = await read_header(rx)
            path = _unique_path(dest, name)
            done = 0
            on_progress(path.name, 0, size)
            with open(path, "wb") as f:
                while done < size:
                    data = bytes(await rx.read(min(CHUNK, size - done)))
                    if not data:
                        raise RuntimeError("stream ended early")
                    f.write(data)
                    done += len(data)
                    on_progress(path.name, done, size)
            await tx.write_all(b"OK")
            await tx.finish()
    except Exception as e:
        if "ApplicationClosed" in str(e) and "error_code: 0" in str(e):
            return 
        log.exception("transfer failed")


async def run_receiver(dest: Path, config_dir: Path, relay=True,
                       on_ticket=print, on_progress=lambda n, d, t: None):
    init_runtime()
    dest.mkdir(parents=True, exist_ok=True)
    ep = await _bind(config_dir, relay)
    if relay:
        await ep.online()  
    on_ticket(str(iroh.EndpointTicket.from_addr(ep.addr())))
    while (incoming := await ep.accept_next()) is not None:
        asyncio.create_task(_handle(incoming, dest, on_progress))