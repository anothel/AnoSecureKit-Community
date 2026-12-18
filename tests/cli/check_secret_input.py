# SPDX-License-Identifier: MPL-2.0
"""Bounded subprocess tests; real POSIX terminals, never the CI runner's tty."""
import os
import pathlib
import subprocess
import sys
import tempfile

cli = os.path.abspath(sys.argv[1])
driver = os.path.abspath(sys.argv[2]) if len(sys.argv) > 2 else None
checks = 0


def run(args, ok=False, via_driver=False, **kw):
    global checks
    command = [driver, 'cli'] if via_driver else [cli]
    p = subprocess.run(command + args, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                       timeout=15, **kw)
    assert p.returncode == (0 if ok else 1), (args, p.returncode, p.stderr)
    assert not p.stdout
    assert b'secret-sentinel' not in p.stderr
    checks += 1
    return p


with tempfile.TemporaryDirectory() as tmp:
    root = pathlib.Path(tmp)
    plain = root / 'plain'
    plain.write_bytes(b'payload\x00\xff')
    # An unrecognized option can contain an inline or misplaced secret.
    output = root / 'unexpected-output'
    for commands, category in (
        (('wrap-key', 'unwrap-key'), 'key wrapping'),
        (('encrypt', 'decrypt'), 'packet'),
        (('seal-file', 'open-file', 'verify-file'), 'file'),
    ):
        expected = f'unsupported {category} option{os.linesep}'.encode()
        for command in commands:
            for token in ('--key-hex=secret-sentinel', 'secret-sentinel'):
                result = run([command, token, 'ignored', '--in', str(plain), '--out', str(output)])
                assert result.stderr == expected
                assert not output.exists()

    password = root / 'password'
    password.write_bytes(b' secret-sentinel\x00\xff\r\n')
    packet = root / 'packet'
    seal = ['seal-file-password', '--in', str(plain), '--out', str(packet)]
    verify = ['verify-file-password', '--in', str(packet)]
    run(seal + ['--password-file', str(password)], ok=True)
    run(verify + ['--password-file', str(password)], ok=True)
    altered = root / 'altered'
    for other in (b' secret-sentinel', b' secret-sentinel\x00\xff\n',
                  b'secret-sentinel\x00\xff\r\n', b' secret-sentinel\x00\xff\r'):
        altered.write_bytes(other)
        run(verify + ['--password-file', str(altered)])

    long_password = root / 'long-password'
    long_password.write_bytes(password.read_bytes() * 200)
    long_packet = root / 'long-packet'
    run(['seal-file-password', '--in', str(plain), '--out', str(long_packet),
         '--password-file', str(long_password)], ok=True)
    run(['verify-file-password', '--in', str(long_packet),
         '--password-file', str(long_password)], ok=True)

    key_text = 'Ab0123cDef456789' * 4
    key = root / 'key'
    key.write_bytes(b' \t\r\n\v\f' + key_text.encode() + b' \t\r\n\v\f')
    key_packet = root / 'key-packet'
    run(['seal-file', '--in', str(plain), '--out', str(key_packet),
         '--key-file', str(key)], ok=True)
    verify_key = ['verify-file', '--in', str(key_packet)]
    run(verify_key + ['--key-hex', key_text.lower()], ok=True)
    bad_keys = (key_text[:-1], key_text + '0', key_text[:-1] + 'g',
                key_text[:31] + ' ' + key_text[32:], ' ' + key_text)
    key_error = b'key must be 64 hex characters' + os.linesep.encode()
    for bad in bad_keys:
        assert run(verify_key + ['--key-hex', bad]).stderr == key_error
    for bad in (b'', b' \t\r\n\v\f', key_text.encode() + b'\x00',
                b'\xa0' + key_text.encode(), key_text[:31].encode() + b'\t' + key_text[32:].encode()):
        key.write_bytes(bad)
        assert run(verify_key + ['--key-file', str(key)]).stderr == key_error
    for sources in [[], ['--password-prompt'], ['--password-fd', '-1'],
                    ['--password-fd', '2147483648'], ['--password-fd', 'x'], ['--secret-sentinel', 'value'],
                    ['--password-prompt', '--password-file', str(password)],
                    ['--password-file', str(password), '--password-prompt'],
                    ['--password-prompt', '--password-prompt'],
                    ['--password-file', str(password), '--password-fd', '0']]:
        run(verify + sources, input=b'secret-sentinel\n')
    empty = root / 'empty'
    empty.write_bytes(b'')
    run(verify + ['--password-file', str(empty)])
    if os.name == 'nt':
        p = run(verify + ['--password-fd', '0'], input=b'')
        assert p.stderr == b'password descriptors are unsupported on this platform' + os.linesep.encode(), p.stderr
    if os.name == 'posix':
        run(['verify-file-password', '--in', str(long_packet), '--password-fd', '0'],
            input=long_password.read_bytes(), ok=True)
        run(verify + ['--password-fd', '0'], input=password.read_bytes(), ok=True)
        run(verify + ['--password-fd', '0'], input=b'')
        run(verify + ['--password-fd', '99'])
        run(['verify-file-password', '--in', '-', '--password-fd', '0'], input=b'')
        import fcntl

        # The existing Linux driver also checks the descriptor count inside
        # the process after cli::run returns. F_GETFL checks the shared flags.
        with password.open('rb') as f:
            fd = f.fileno()
            flags = fcntl.fcntl(fd, fcntl.F_GETFL) | os.O_NONBLOCK
            fcntl.fcntl(fd, fcntl.F_SETFL, flags)
            run(verify + ['--password-fd', str(fd)], pass_fds=(fd,), ok=True,
                via_driver=driver is not None)
            assert fcntl.fcntl(fd, fcntl.F_GETFL) == flags
            assert f.tell() == password.stat().st_size
            run(verify + ['--password-fd', str(fd)], pass_fds=(fd,),
                via_driver=driver is not None)
            assert fcntl.fcntl(fd, fcntl.F_GETFL) == flags
        fd_packet = root / 'fd-packet'
        run(['seal-file-password', '--in', str(plain), '--out', str(fd_packet),
             '--password-fd', '0'], input=password.read_bytes(), ok=True)
        opened = root / 'opened'
        run(['open-file-password', '--in', str(fd_packet), '--out', str(opened),
             '--password-fd', '0'], input=password.read_bytes(), ok=True)
        assert opened.read_bytes() == plain.read_bytes()
        reader, writer = os.pipe()
        try:
            os.write(writer, password.read_bytes())
            os.close(writer)
            writer = -1
            run(['verify-file-password', '--in', '-', '--password-fd', str(reader)],
                input=packet.read_bytes(), pass_fds=(reader,), ok=True)
        finally:
            os.close(reader)
            if writer >= 0:
                os.close(writer)
        # An open writer would make a premature descriptor read hang.
        reader, writer = os.pipe()
        try:
            p = run(verify + ['--password-fd', str(reader), '--password-file', str(password)],
                    pass_fds=(reader,), input=b'')
            assert p.stderr == b'conflicting password sources\n'
        finally:
            os.close(reader)
            os.close(writer)
        import pty
        import select
        import termios
        import time

        def prompt(data, ok, expected=b'secret-sentinel', error=None):
            global checks
            master, slave = pty.openpty()
            before = termios.tcgetattr(slave)
            out = root / ('prompt-' + str(time.monotonic_ns()))
            args = ['seal-file-password', '--in', str(plain), '--out', str(out), '--password-prompt']
            p = subprocess.Popen([cli] + args, stdin=slave, stdout=subprocess.PIPE,
                                 stderr=subprocess.PIPE)
            try:
                deadline = time.monotonic() + 5
                while termios.tcgetattr(slave)[3] & termios.ECHO:
                    assert p.poll() is None, 'prompt exited before disabling echo'
                    assert time.monotonic() < deadline, 'echo-disable timeout'
                    time.sleep(.01)
                os.write(master, data)
                stdout, stderr = p.communicate(timeout=15)
                assert p.returncode == (0 if ok else 1), stderr
                assert not stdout and b'secret-sentinel' not in stderr
                if error:
                    assert stderr == b'Password: ' + error + b'\n'
                assert termios.tcgetattr(slave) == before, 'terminal mode not restored'
                assert not select.select([master], [], [], .05)[0], 'terminal echoed input'
                assert out.exists() == ok
                checks += 1
                if ok:
                    password.write_bytes(expected)
                    run(['verify-file-password', '--in', str(out), '--password-file', str(password)], ok=True)
            finally:
                if p.poll() is None:
                    p.kill()
                    p.wait()
                os.close(master)
                os.close(slave)

        prompt(b'a\x11b\n', True, b'a\x11b')
        prompt(b'a\x13b\r', True, b'a\x13b')
        prompt(b'x' * 4096 + b'\n', True, b'x' * 4096)
        prompt(b'secret-sentinel\n', True)
        prompt(b'secret-sentineX\x7fl\n', True)
        prompt(b'\x08 leading\x00x\x08 \r', True, b' leading\x00 ')
        prompt(b'\n', False, error=b'\npassword must not be empty')
        for control in (b'\x03', b'\x04', b'\x1a'):
            prompt(b'secret-sentinel' + control, False, error=b'password input cancelled')
        prompt(b'x' * 4097 + b'\n', False, error=b'password input too long')
print(f'{checks} CLI invocations passed')
