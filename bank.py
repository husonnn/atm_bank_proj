#
# A bank (server) in Python - CSCI 368
# Adapted from Ivan Velichko's TCP Sockets Tutorial
# Any/all of this code can be 

import sys
import argparse
import ipaddress
import socket
import cryptography as crypt
from cryptography import rsa
from cryptography.hazmat.primitives import serialization
from cryptography import x509
from cryptography.x509.oid import NameOID
from cryptography.hazmat.primitives import hashes
import datetime
import money as mon
from helper import create_auth_file, make_context
from os import _exit as quit

def main():
    # TODO: parse arguments (see example in atm.py)
    parser = argparse.ArgumentParser()
    parser.add_argument('-p', help="port number", type=int)
    parser.add_argument('-i', type=str)
    parser.add_argument('-s', help="auth file")
    parser.add_argument('-c', help="card file")

    args = parser.parse_args()

    #
    # Now, sanitize the inputs
    #

    # Port sanitization
    if args.p:
        if args.p > 65535 or args.p < 1024:
            raise ValueError(255)
    else:
        args.p = 3000

    # IP sanitization
    if args.i:
        try:
            ipaddress.ip_address(args.i)
        except ValueError:
            raise ValueError(255)
        except ZeroDivisionError:
            raise ValueError(255)
    else:
        args.i = "127.0.0.1"

    # Auth File
    if args.s:
        try:
            with open(args.s, "w") as file:
                file.close()
        except FileNotFoundError:
            raise ValueError(255)
    else:
        args.s = "bank.auth"


    try:
        create_auth_file(args.s)
    except FileExistsError:
        print("auth file already exists", file=sys.stderr)
        sys.exit(255)

    print("created")
    ctx = make_context(args.s, server=True)

    # Set up socket
    serv_sock = socket.socket(
        socket.AF_INET,      # IPv4 Internet socket
        socket.SOCK_STREAM,  # stream-oriented socket
        proto=0              # choose the default protocol: TCP for AF_INET + SOCK_STREAM
    )

    # start listening
    serv_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    serv_sock.bind((args.i, args.p))
    serv_sock.listen(10) # argument determines max number of queued connections

    # Main loop: accept a connection, receive, send
    while True:
        # accept a new connection from the backlog queue
        conn, client_addr = serv_sock.accept()
        conn.settimeout(10)

        try:
            client_sock = ctx.wrap_socket(conn, server_side=True)
        except OSError:
            conn.close()
            continue

        with client_sock:
            try:
                data = client_sock.recv(2048)
                text = data.decode("utf-8")
                client_sock.sendall(data)
                
            except OSError:
                pass


if __name__ == "__main__":
    main()
