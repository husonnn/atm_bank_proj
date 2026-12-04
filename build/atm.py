#
# An ATM (client) in Python - CSCI 368
#
#

import sys
import argparse     # https://docs.python.org/3/library/argparse.html
import socket       # https://docs.python.org/3/library/socket.html
import ipaddress
import os
import json
import helper 
from helper import create_auth_file, make_context, send_msg, recv_exact, recv_msg, format_amount, EditedArgParser, parse_amount
from os import _exit as quit

def main():
    # makes errors exit with 255
    p = EditedArgParser()

    p.add_argument("-a", required=True) # account name
    p.add_argument("-p", type=int, default=3000) # port
    p.add_argument("-s", default="bank.auth") # auth file 
    p.add_argument("-i", default="127.0.0.1") # ip
    p.add_argument("-c") #card file
    p.add_argument("-n"); p.add_argument("-d"); p.add_argument("-w") # new acc; deposit; withdraw
    p.add_argument("-g", action="store_true") # flag
    args = p.parse_args()

    # sanitize (any failure -> 255)
    try:
        # acc name
        if not (1 <= len(args.a) <= 122): 
            sys.exit(255)

        # port
        if not (1024 <= args.p <= 65535): 
            sys.exit(255)

        # ip
        ipaddress.ip_address(args.i)

        # auth file
        if not os.path.isfile(args.s): 
            sys.exit(255)

        # transactions
        ops = [x for x in (args.n, args.d, args.w) if x is not None] + ([True] if args.g else [])
        if len(ops) != 1: 
            sys.exit(255)

        # card file
        if args.c is None: 
            args.c = args.a + ".card"

        
        request = {"account": args.a}

        # default
        if args.n is not None:
            if os.path.exists(args.c): 
                sys.exit(255)       
            secret = os.urandom(32).hex()
            request.update(op="new", amount=parse_amount(args.n), card=secret)
        else:
            with open(args.c) as f:
                secret = f.read().strip()
            if args.d is not None: 
                request.update(op="deposit", amount=parse_amount(args.d), card=secret)
            elif args.w is not None: 
                request.update(op="withdraw", amount=parse_amount(args.w), card=secret)
            else: 
                request.update(op="balance", card=secret)
    except (ValueError, OSError):
        sys.exit(255)
    
    # tls
    ctx = make_context(args.s, server=False)
    try:
        with socket.create_connection((args.i, args.p), timeout=10) as sock:
            with ctx.wrap_socket(sock) as ssock:
                send_msg(ssock, json.dumps(request).encode())
                response = json.loads(recv_msg(ssock))
    except Exception:
        sys.exit(63)

    if not isinstance(response, dict) or not response.get("ok"):
        sys.exit(255)


    # only now write the card
    if request["op"] == "new":                              
        try:
            fd = os.open(args.c, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(fd, "w") as f:
                f.write(secret)
        except OSError:
            sys.exit(255)

    out = {"account": response["account"]}
    for key in ("initial_balance", "deposit", "withdraw", "balance"):
        if key in response:
            out[key] = response[key]

    # format the return
    parts = [f'"{k}":{format_amount(v) if k != "account" else json.dumps(v)}' for k, v in out.items()]
    print("{" + ",".join(parts) + "}", flush=True)

if __name__ == "__main__":
    main()