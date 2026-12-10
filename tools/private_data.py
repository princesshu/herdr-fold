"""The private data a public text must not hold, one definition for the privacy test (tests/test_repo_privacy.py) and
the issue guard (tools/issue_guard.py): e-mail, IP and MAC addresses, home folder paths, keys and tokens. Each detector
yields (kind, start) for a line, placeholders and documentation addresses left out; nothing here reads a machine."""
import ipaddress
import re

EMAIL = re.compile(r"\b([A-Za-z0-9._%+-]+)@([A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,})\b")
EMAIL_DOMAINS_OK = ("example.com", "example.org", "example.net", "tail0000.ts.net")
IPV4 = re.compile(r"(?<![\w.])(\d{1,3}(?:\.\d{1,3}){3})(?![\w.])")
# documentation ranges, loopback, and a small placeholder range for Tailscale; every other Tailscale address (the
# 100.64/10 block) and home network address is caught
IPV4_OK = [ipaddress.ip_network(n) for n in ("192.0.2.0/24", "198.51.100.0/24", "203.0.113.0/24", "100.115.92.0/23",
                                             "127.0.0.0/8", "0.0.0.0/32")]
# a home folder: under /Users, /home or C:\\Users, in the name of Claude's project folder, and the tilde-user form
HOME_PATH = re.compile(r"/Us" r"ers/([^/\s'\"`<>]+)|/ho" r"me/([^/\s'\"`<>]+)"
                       r"|[A-Za-z]:(?:\\\\|\\|/)Users(?:\\\\|\\|/)([^\\/\s'\"`<>]+)"
                       r"|(?<![A-Za-z0-9])-Us" r"ers-([A-Za-z0-9_.]+)|(?<![\w~])~([A-Za-z_][\w.-]*)(?=/)")
IPV6 = re.compile(r"(?<![\w:.])([0-9A-Fa-f]{0,4}(?::[0-9A-Fa-f]{0,4}){2,7})(?![\w:])")
# the documentation range, loopback and unspecified
IPV6_OK = [ipaddress.ip_network(n) for n in ("2001:db8::/32", "::1/128", "::/128")]
MAC = re.compile(r"(?<![0-9A-Fa-f:-])((?:[0-9A-Fa-f]{2}[:-]){5}[0-9A-Fa-f]{2})(?![0-9A-Fa-f:-])")
MAC_OK = re.compile(r"00:00:5e:00:53:[0-9a-f]{2}|00:00:00:00:00:00")         # RFC 7042's documentation addresses
HOME_NAMES_OK = {"dev", "a", "a_b", "you", "x", "Shared", "Test"}
SECRET = re.compile(r"gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|\bsk-(?:ant-)?[A-Za-z0-9_-]{20,}"
                    r"|AKIA[0-9A-Z]{16}|xox[abpr]-[A-Za-z0-9-]{10,}|AIza[0-9A-Za-z_-]{30,}"
                    r"|-----BEGIN [A-Z ]*PRIVATE KEY")


def allowed_email(local, domain):
    domain = domain.lower()
    if (local, domain) == ("git", "github.com"):           # ssh remote syntax, not a mailbox
        return True
    if domain == "users.noreply.github.com":                # no mailbox: a GitHub login, public on every commit
        return True
    return domain.endswith(".example") or any(domain == ok or domain.endswith("." + ok) for ok in EMAIL_DOMAINS_OK)


def emails(line):
    return [("e-mail address", m.start()) for m in EMAIL.finditer(line) if not allowed_email(m.group(1), m.group(2))]


def ips(line, tailnet=()):
    """IPv4 and IPv6 addresses of LINE; one in TAILNET (this machine's Tailscale addresses) is named so."""
    found = []
    for m in IPV4.finditer(line):
        try:
            ip = ipaddress.ip_address(m.group(1))
        except ValueError:
            continue
        if m.group(1) in tailnet:
            found.append(("tailnet address", m.start()))
        elif not any(ip in net for net in IPV4_OK):
            found.append(("IP address", m.start()))
    for m in IPV6.finditer(line):
        if sum(1 for group in m.group(1).split(":") if group) < 3:      # ::1, a slice [::2], a::b
            continue
        try:
            ip = ipaddress.IPv6Address(m.group(1))
        except ValueError:
            continue
        if not any(ip in net for net in IPV6_OK) and m.group(1).lower() not in tailnet:
            found.append(("IP address", m.start()))
    return found


def macs(line):
    return [("MAC address", m.start()) for m in MAC.finditer(line)
            if not MAC_OK.fullmatch(m.group(1).lower().replace("-", ":"))]


def homes(line):
    return [("home folder path", m.start()) for m in HOME_PATH.finditer(line)
            if next(g for g in m.groups() if g is not None) not in HOME_NAMES_OK]


def secrets(line):
    return [("secret", m.start()) for m in SECRET.finditer(line)][:1]      # one per line, as the test counts


def find(text):
    """[(kind, offset in TEXT)] for everything private in TEXT."""
    found, offset = [], 0
    for line in text.splitlines(keepends=True):
        for detect in (emails, ips, macs, homes, secrets):
            found += [(kind, offset + start) for kind, start in detect(line)]
        offset += len(line)
    return found
