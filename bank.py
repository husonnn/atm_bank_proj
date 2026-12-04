#
# A bank (server) in Python - CSCI 368
# Adapted from Ivan Velichko's TCP Sockets Tutorial
# Any/all of this code can be 

import sys
import argparse
import ipaddress
import socket
import cryptography as crypt
from cryptography.hazmat.primitives import serialization
from cryptography import x509
from cryptography.x509.oid import NameOID
from cryptography.hazmat.primitives import hashes
import datetime
import money as mon
from helper import create_auth_file, make_context
from os import _exit as quit
import sys, socket, ipaddress, os, json, hashlib, hmac
from helper import (create_auth_file, make_context, send_msg, recv_msg,
                    EditedArgParser)

accounts = {}   # name -> {"hash": sha256 hex of card secret, "balance": int cents}

def handle_request(sock):
    req = json.loads(recv_msg(sock))
    if not isinstance(req, dict): raise ValueError
    acct, op, card = req.get("account"), req.get("op"), req.get("card")
    if not isinstance(acct, str) or not isinstance(card, str) or len(card) != 64:
        raise ValueError
    card_hash = hashlib.sha256(card.encode()).hexdigest()
    amount = req.get("amount")
    if op != "balance":
        if type(amount) is not int or amount < 0: raise ValueError

    resp = {"ok": False}
    if op == "new":
        if acct not in accounts:                    # (also enforce your spec's minimum balance)
            accounts[acct] = {"hash": card_hash, "balance": amount}
            resp = {"ok": True, "account": acct, "initial_balance": amount}
    else:
        a = accounts.get(acct)
        if a and hmac.compare_digest(a["hash"], card_hash):
            if op == "deposit" and amount > 0:
                a["balance"] += amount
                resp = {"ok": True, "account": acct, "deposit": amount}
            elif op == "withdraw" and 0 < amount <= a["balance"]:
                a["balance"] -= amount
                resp = {"ok": True, "account": acct, "withdraw": amount}
            elif op == "balance":
                resp = {"ok": True, "account": acct, "balance": a["balance"]}
    send_msg(sock, json.dumps(resp).encode())

def main():
    p = EditedArgParser()
    p.add_argument("-p", type=int, default=3000)
    p.add_argument("-i", default="127.0.0.1")
    p.add_argument("-s", default="bank.auth")
    p.add_argument("-c")
    args = p.parse_args()

    try:
        if not (1024 <= args.p <= 65535): sys.exit(255)
        ipaddress.ip_address(args.i)
    except ValueError:
        sys.exit(255)

    try:
        create_auth_file(args.s)
    except OSError:                                  # exists, or bad directory
        sys.exit(255)
    print("created", flush=True)

    ctx = make_context(args.s, server=True)
    serv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    serv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    serv.bind((args.i, args.p))
    serv.listen(10)

    while True:
        conn, _ = serv.accept()
        conn.settimeout(10)
        try:
            client = ctx.wrap_socket(conn, server_side=True)
        except OSError:
            conn.close()
            continue
        with client:
            try:
                handle_request(client)
            except Exception:
                pass                                 # bad client: drop, keep serving

if __name__ == "__main__":
    main()