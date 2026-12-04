import datetime, os, ssl, struct, argparse, re, sys
from cryptography import x509
from cryptography.x509.oid import NameOID
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa


STRICT_AMOUNTS = False

AMOUNT = re.compile(r"(0|[1-9][0-9]*)(\.[0-9]{2})" if STRICT_AMOUNTS
                    else r"(0|[1-9][0-9]*)(\.[0-9]{1,2})?")

# make auth file
def create_auth_file(path):
    # key creation
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "bank-auth")])
    now = datetime.datetime.now(datetime.timezone.utc)
    # create self signed cert
    cert = (
        x509.CertificateBuilder()
        .subject_name(name).issuer_name(name)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - datetime.timedelta(minutes=1))
        .not_valid_after(now + datetime.timedelta(days=365))
        .add_extension(x509.BasicConstraints(ca=True, path_length=None), critical=True)
        .add_extension(x509.SubjectKeyIdentifier.from_public_key(key.public_key()), critical=False)
        .sign(key, hashes.SHA256())
    )
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "wb") as f:
        f.write(cert.public_bytes(serialization.Encoding.PEM))
        f.write(key.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.PKCS8,
            serialization.NoEncryption(),
        ))

# tls
def make_context(auth_path, server):
    proto = ssl.PROTOCOL_TLS_SERVER if server else ssl.PROTOCOL_TLS_CLIENT
    ctx = ssl.SSLContext(proto)
    ctx.minimum_version = ssl.TLSVersion.TLSv1_3
    ctx.load_cert_chain(auth_path)        
    ctx.load_verify_locations(auth_path)  
    ctx.verify_mode = ssl.CERT_REQUIRED   
    if not server:
        ctx.check_hostname = False        
    return ctx

def recv_exact(sock, n):
    buf = b""
    while len(buf) < n:
        chunk = sock.recv(n - len(buf))
        if not chunk:
            raise ConnectionError("closed early")
        buf += chunk
    return buf

def recv_msg(sock):
    (length,) = struct.unpack("!I", recv_exact(sock, 4))
    if length > 4096:
        raise ValueError("too big")
    return recv_exact(sock, length)

def send_msg(sock, payload: bytes):
    sock.sendall(struct.pack("!I", len(payload)) + payload)

def parse_amount(s):                                  
    m = AMOUNT.fullmatch(s)
    if not m: raise ValueError
    whole = int(m.group(1))                            
    frac = (m.group(2) or ".")[1:].ljust(2, "0")      
    cents = whole * 100 + int(frac)
    if cents > 429496729599: raise ValueError       
    return cents

class EditedArgParser(argparse.ArgumentParser):  
    def error(self, message):
        sys.exit(255)  

def format_amount(cents):
    return f"{cents // 100}.{cents % 100:02d}"