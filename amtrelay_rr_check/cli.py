import os
import sys


def decimal(text, maximum):
    return 1 <= len(text) <= 3 and all('0' <= c <= '9' for c in text) and int(text) <= maximum


def ipv4(text):
    parts = text.split('.')
    return len(parts) == 4 and all(decimal(part, 255) for part in parts)


def ipv6(text):
    groups = 8
    if '.' in text:
        head, separator, tail = text.rpartition(':')
        if not separator or not ipv4(tail):
            return False
        if head.endswith(':'):
            head += ':'
        text = head
        groups = 6
    if text.count('::') > 1:
        return False
    compressed = '::' in text
    if compressed:
        left, right = text.split('::')
        parts = (left.split(':') if left else []) + (right.split(':') if right else [])
    else:
        parts = text.split(':')
    if not all(1 <= len(part) <= 4 and all(c in '0123456789abcdefABCDEF' for c in part) for part in parts):
        return False
    return len(parts) < groups if compressed else len(parts) == groups


def name(text):
    if text == '.':
        return True
    parts = text.split('.')
    if parts[-1] == '':
        parts.pop()
    letters = 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ'
    digits = '0123456789'
    return all(1 <= len(part) <= 63 and part[0] in letters and part[-1] in letters + digits and all(c in letters + digits + '-' for c in part) for part in parts)


def check_bytes(data):
    if len(data) > 4096:
        return 'too-long'
    if b'\0' in data:
        return 'bad-encoding'
    try:
        text = data.decode('utf-8')
    except UnicodeDecodeError:
        return 'bad-encoding'
    if text.endswith('\n'):
        text = text[:-1]
        if text.endswith('\r'):
            text = text[:-1]
    if text.startswith('\ufeff') or '\n' in text or '\r' in text or '(' in text or ')' in text:
        return 'bad-shape'
    tokens = [part for part in text.replace('\t', ' ').split(' ') if part]
    if tokens and all('a' <= c <= 'z' or 'A' <= c <= 'Z' for c in tokens[0]):
        if tokens[0].lower() != 'amtrelay':
            return 'bad-type'
        tokens = tokens[1:]
    if len(tokens) != 4:
        return 'bad-shape'
    precedence, dbit, relay_type, relay = tokens
    if not decimal(precedence, 255):
        return 'bad-precedence'
    if dbit not in ('0', '1'):
        return 'bad-dbit'
    if not decimal(relay_type, 127):
        return 'bad-type'
    kind = int(relay_type)
    if kind > 3:
        return 'unknown-type'
    valid = (relay == '.' if kind == 0 else ipv4(relay) if kind == 1 else ipv6(relay) if kind == 2 else name(relay))
    return None if valid else 'bad-relay'


def main():
    if len(sys.argv) != 2:
        print('usage', file=sys.stderr)
        return 2
    try:
        fd = os.open(sys.argv[1], os.O_RDONLY)
        try:
            data = b''
            while len(data) < 4097:
                chunk = os.read(fd, 4097 - len(data))
                if not chunk:
                    break
                data += chunk
        finally:
            try:
                os.close(fd)
            except OSError:
                pass
    except OSError:
        print('unreadable', file=sys.stderr)
        return 2
    result = check_bytes(data)
    if result is not None:
        print('error ' + result)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
