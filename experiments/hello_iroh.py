import asyncio
import iroh

ALPN = b"opensend/0"  # a protocol name both sides must agree on


async def serve(ep):
    incoming = await ep.accept_next()                 # wait for a connection
    conn = await (await incoming.accept()).connect()  # finish handshake
    bi = await conn.accept_bi()                       # a two-way stream
    msg = bytes(await bi.recv().read_to_end(1024))
    await bi.send().write_all(b"echo: " + msg)
    await bi.send().finish()
    await asyncio.sleep(1)                            # let the reply flush


async def main():
    # iroh runs on Rust threads; tell it which asyncio loop to report to
    iroh.iroh_ffi.uniffi_set_event_loop(asyncio.get_running_loop())

    # relay disabled so this works offline on one machine
    def opts(**k):
        return iroh.EndpointOptions(preset=iroh.preset_n0_disable_relay(), **k)

    server = await iroh.Endpoint.bind(opts(alpns=[ALPN]))
    ticket = str(iroh.EndpointTicket.from_addr(server.addr()))
    task = asyncio.create_task(serve(server))

    client = await iroh.Endpoint.bind(opts())
    addr = iroh.EndpointTicket.from_string(ticket).endpoint_addr()
    conn = await client.connect(addr, ALPN)
    bi = await conn.open_bi()
    await bi.send().write_all(b"hello")
    await bi.send().finish()
    print(bytes(await bi.recv().read_to_end(1024)))
    await task


asyncio.run(main())