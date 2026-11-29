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
    # TODO: add more arguments (check out the argparse docs)
    
    args = parser.parse_args()

    # Now, sanitize the inputs
    # Account name sanitization
    if len(args.a) > 122 or len(args.a) < 1:
        raise ValueError(255)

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

    # Auth file sanitization
    if args.s:
        try:
            with open(args.s, "w") as file:
                file.close()
        except FileNotFoundError:
            raise ValueError(255)
    else:
        args.g = "bank.auth"

    # Card file sanitization
    if args.c == None:
        args.c = args.a + ".card"
    


    # Create a client TCP socket
    client_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

    # Connect to the server
    # TODO: replace the hardcoded IP and port with command line arguments
    client_sock.connect((args.i, args.p))


    # Send/receive some data
    # TODO: do something more interesting than send 'Hello world!'!
    # Note that Python's send and recv methods expect bytes! check out encode + decode methods
    client_sock.sendall(b'Hello world!')
    client_sock.shutdown(socket.SHUT_WR)

    chunks = []
    while True:
        data = client_sock.recv(2048)
        if not data:
            break
        chunks.append(data)
    print('Received', repr(b''.join(chunks)))

    # Disconnect from the server:
    client_sock.close()



if __name__ == "__main__":
    main()
