#
# An ATM (client) in Python - CSCI 368
#
#

import sys
import argparse     # https://docs.python.org/3/library/argparse.html
import socket       # https://docs.python.org/3/library/socket.html
import ipaddress
import cryptography as crypt
import money as mon
import os
import json
import helper 
from helper import create_auth_file, make_context, send_msg, recv_exact, recv_msg
from os import _exit as quit


class EditedArgParser(argparse.ArgumentParser):
    def error(self, message):
        # Print the error message to standard error
        sys.stderr.write(f"Error: {message}\n")
        # Exit with your custom error code (e.g., 1 instead of 2)
        self.exit(255)


def main():
    # Parse arguments
    parser = argparse.ArgumentParser()
    parser.add_argument("-a", help="account name (required)", required=True, type=str)
    parser.add_argument("-p", help="port number", type=int)
    parser.add_argument("-s", help="authorization file")
    parser.add_argument("-i", help="ip address", type=str)
    parser.add_argument("-c", help="card file")
    parser.add_argument("-n", type=float, help="create account with this balance")
    parser.add_argument("-d", type=float, help="deposit amount")
    parser.add_argument("-w", type=float, help="withdraw amount")
    parser.add_argument("-g", action="store_true", help="get balance")
    # TODO: add more arguments (check out the argparse docs)
    
    args = parser.parse_args()

    # Now, sanitize the inputs
    # Account name sanitization
    if len(args.a) > 122 or len(args.a) < 1:
        raise ValueError(255)

    # IP sanitization
    ipaddress.ip_address(args.i)
    if not os.path.exists(args.s):
        sys.exit(255)
    if args.c is None:
        args.c = args.a + ".card" 

    request = {"account": args.a}

    if args.n is not None:
        # new account: create the card file locally with a random secret
        secret = os.urandom(32).hex()
        fd = os.open(args.c, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w") as f:
            f.write(secret)
        request.update(op="new", amount=args.n, card=secret)
    else:
        with open(args.c) as f:
            secret = f.read().strip()
        if args.d is not None:
            request.update(op="deposit", amount=args.d, card=secret)
        elif args.w is not None:
            request.update(op="withdraw", amount=args.w, card=secret)
        elif args.g:
            request.update(op="balance", card=secret)
        else:
            sys.exit(255)
    ctx = make_context(args.s, server=False)

    try:
        with socket.create_connection((args.i, args.p), timeout=10) as sock:
            with ctx.wrap_socket(sock) as ssock:      # TLS handshake here
                send_msg(ssock, json.dumps(request).encode())
                response = json.loads(recv_msg(ssock))
    except Exception:
        sys.exit(63)                                   # check your spec's exit code for network errors

    print(json.dumps(response), flush=True)            # match the output format your spec requires

if __name__ == "__main__":
    main()