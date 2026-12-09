"command line interface for OpenSend, temporary until I have a proper GUI"
import argparse
import asyncio
import sys
import time 
from pathlib import Path  
from .receiver import run_receiver
from .sender import send_files 

_t0: dict[str, float] = {} 

def show_progress(name:str, done: int, total:int):
    start = _t0.setdefault(name, time.time())
    pct = done / total * 100 if total else 100
    mbs = done / max(time.time() - start, 1e-6) / 1e6
    end = "\n" if done >= total else ""
    sys.stdout.write(f"\r{name}: {pct:5.1f}%  {mbs:6.1f} MB/s{end}")
    sys.stdout.flush()

def main():
    ap = argparse.ArgumentParser(prog="OpenSend")
    ap.add_argument("--no-relay", action="store_true", help="dont use the relay, youre cooked")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("receive", help="wait patienly for the files bro")
    r.add_argument("--dest", type=Path, default=Path.home() / "Downloads")
    s = sub.add_parser("send", help="send files to a ticket, bro")
    s.add_argument("ticket")
    s.add_argument("files", nargs="+")
    args = ap.parse_args()
    relay = not args.no_relay

    try:
        if args.cmd == "receive":
            def on_ticket(t):
                print(f"ticket (paste on the sender):\n\n{t}\n")
                print(f"Saving to {args.dest} Ctrl+C to stop")
            asyncio.run(run_receiver(
                args.dest, Path.home() / ".config" / "opensed",
                relay, on_ticket, show_progress))
        else:
            asyncio.run(send_files(args.ticket, args.files, relay, show_progress))
    except KeyboardInterrupt:
        pass



if __name__ == "__main__":
    main()


