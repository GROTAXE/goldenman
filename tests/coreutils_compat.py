#!/usr/bin/env python3
"""Exercise the actual resolver, GNU data commands, and simulated Linux entry points."""

import hashlib
import os
from pathlib import Path
import platform
import re
import shlex
import shutil
import stat
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
APP = (ROOT / 'goldenman').read_text()
INSTALLER = (ROOT / 'install.sh').read_text()
BASH = os.environ.get('GOLDENMAN_TEST_BASH') or shutil.which('bash')
GNU_DIRS = (
    os.environ.get('GOLDENMAN_TEST_GNUBIN'),
    '/opt/homebrew/opt/coreutils/libexec/gnubin',
    '/usr/local/opt/coreutils/libexec/gnubin',
    '/usr/bin',
)
BEGIN = '# BEGIN shared GNU Coreutils resolver'
END = '# END shared GNU Coreutils resolver'


def shell(code, cwd, env, inputs='', status=0):
    result = subprocess.run(
        [BASH, *code], cwd=cwd, env=env, input=inputs, text=True,
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=30,
    )
    if result.returncode != status:
        raise AssertionError(f'{code[:1]}: expected {status}, got {result.returncode}\n{result.stdout}')
    return result.stdout


def require(output, *strings):
    for string in strings:
        assert string in output, f'Missing {string!r} in:\n{output}'


def substitute(text, old, new):
    assert old in text, old
    return text.replace(old, new)


def executable(path, text):
    path.write_text(text)
    path.chmod(0o755)
    return path


def gnubin(name):
    for directory in GNU_DIRS:
        if not directory or not Path(directory).is_dir():
            continue
        for prefix in ('', 'gnu', 'g'):
            binary = Path(directory) / (prefix + name)
            if binary.is_file():
                result = subprocess.run([binary, '--version'], text=True, capture_output=True)
                banner = result.stdout.split('\n')[0]
                if '(GNU coreutils)' in banner or (
                    '(coreutils)' in banner and 'Free Software Foundation, Inc.' in result.stdout
                ):
                    return binary
    raise SystemExit(f'GNU {name} is required for this test. Set GOLDENMAN_TEST_GNUBIN.')


def resolver(text):
    return text[text.index(BEGIN):text.index(END) + len(END)]


def linux_copy(text):
    text = text.replace('[[ $OSTYPE == linux* ]]', 'true')
    text = re.sub(r'^gm_system_dirs=\(.*?\)$', 'gm_system_dirs=("$FIXTURE/trusted")', text,
                  flags=re.M | re.S)
    text = substitute(text, 'gm_trust_find=/usr/bin/find', 'gm_trust_find="$FIXTURE/metadata-find"')
    text = substitute(text, 'gm_bootstrap_dirs=(/usr/bin /bin)', 'gm_bootstrap_dirs=("$FIXTURE/trusted")')
    return substitute(text, '    /usr/*|/bin|', '''    "$FIXTURE"/trusted|"$FIXTURE"/trusted/*|"$FIXTURE"/alternate|"$FIXTURE"/alternate/*|"$FIXTURE"/local-bin|/usr/*|/bin|''')

# Model root ownership in the guest while honoring real modes and symlink hops.
METADATA_FIND = r"""
import os
from pathlib import Path
import stat
import sys

_, flag, name, depth, zero, output_flag, format_string = sys.argv
assert (flag, depth, zero, output_flag) == ('-P', '-maxdepth', '0', '-printf')
path = Path(name)
metadata = path.lstat()
fixture = Path(os.environ['FIXTURE'])
mode = stat.S_IMODE(metadata.st_mode) if fixture in path.parents else 0o755
owner = 1000 if path.name == 'wrong-owner' else 0
kind = 'l' if path.is_symlink() else 'd' if path.is_dir() else 'f'
target = os.readlink(path) if kind == 'l' else ''
data = f'{owner} {mode:o}'
if format_string == '%U %m %y %l.':
    data += f' {kind} {target}.'
else:
    assert format_string == '%U %m'
sys.stdout.write(data)
"""

def stat_probe(name):
    if name != 'stat':
        return ''
    return """if [[ $1 == -L && $2 == -c && $3 == '%u %a' ]]; then
  printf '0 755\\n'
  exit
fi
"""


LINUX_TOOLS = r"""
import os
from pathlib import Path
import sys

name = Path(sys.argv[0]).name
args = sys.argv[1:]
fixture = Path(os.environ['FIXTURE'])
disk = os.environ['FIXTURE_DISK']
dev = fixture / 'dev'
partition = disk + 'p1'
backup = fixture / 'Backup Folder'
major = '259' if disk.startswith('nvme') else '179'
nodes = {
    disk: (f'{major}:0', 'disk', 'SOURCE-WWN'),
    partition: (f'{major}:1', 'part', ''),
    'sda': ('8:0', 'disk', 'BACKUP-WWN'),
    'sda1': ('8:1', 'part', ''),
}
def escape(value):
    return str(value).replace(' ', r'\x20')
def mount(number, path, node, uuid):
    return dict(zip(
        ('ID','TARGET','SOURCE','FSTYPE','MAJ:MIN','FS-OPTIONS','VFS-OPTIONS','UUID','FSROOT'),
        (number, path, dev / node, 'ext4', nodes[node][0], 'rw,relatime', 'rw', uuid, '/'),
    ))

if name == 'findmnt':
    if args == ['--version']:
        print('findmnt from util-linux 2.39.3')
        sys.exit(0)
    if args[0] != '-knrv' or os.environ.get('BAD_FINDMNT'):
        sys.exit(2)
    mounts = [mount(1, '/', partition, 'ROOT'), mount(2, backup, 'sda1', 'EXTERNAL')]
    if '-T' in args:
        path = Path(args[args.index('-T') + 1])
        mounts = [mounts[1] if path == backup or backup in path.parents else mounts[0]]
    for record in mounts:
        print(' '.join(escape(record[key]) for key in args[args.index('-o') + 1].split(',')))
elif name == 'lsblk':
    flag, fields = args[:2]
    node = Path(args[-1]).name if '--' in args else ''
    if fields == 'NAME,MAJ:MIN,TYPE,WWN':
        assert flag in ('-snrpo', '-dnrpo'), args
        parents = {partition: disk, 'sda1': 'sda'}
        selected = [node, parents[node]] if node in parents else [node]
        for item in selected if node else nodes:
            print(escape(dev / item), *nodes[item])
    elif fields == 'MAJ:MIN,TYPE,WWN':
        print(*nodes[node])
    elif fields == 'SIZE,SERIAL':
        assert flag == '-bdnro', args
        print('64000000 FIXTURE-SERIAL')
    elif fields == 'SIZE' and flag == '-bdnro':
        print(64000000)
    elif fields == 'LABEL':
        print('BACKUP')
    else:
        sys.exit(f'Unhandled lsblk: {args}')
elif name == 'flock':
    assert args == ['--help'], args
    print('--conflict-exit-code')
elif name in ('sudo', 'doas'):
    assert Path(args[0]).is_absolute(), args
    assert Path(args[0]).parent in (fixture / 'trusted', fixture / 'alternate'), args
    with (fixture / 'privileged.log').open('a') as log:
        log.write(args[0] + '\n')
    if Path(args[0]).name.endswith('install'):
        assert args[1:5] == ['-o', 'root', '-g', 'root'], args
        args = args[:1] + args[5:]
    os.execv(args[0], args)
elif name == 'blockdev':
    sys.exit('This suite must never open a block device.')
else:
    sys.exit(f'Unhandled command: {name}')
"""


def copy_and_checksum(app, fixture, env, raw):
    harness = app.removesuffix('main "$@"\n') + r'''
gm_resolve dd trusted && gm_resolve sha256sum || exit 1
elevate=$(gm_trusted_command sudo) || elevate=$(gm_trusted_command doas) || exit 1
as_root "${gm_core_path[dd]}" if="$FIXTURE/input file" of="$FIXTURE/output file" \
  bs=4M iflag=fullblock status=progress || exit 1
gm_core sha256sum < "$FIXTURE/output file"
'''
    (fixture / 'input file').write_bytes(raw)
    path = executable(fixture / 'regular-file-check', harness)
    require(shell([str(path)], fixture, env), hashlib.sha256(raw).hexdigest())
    assert (fixture / 'output file').read_bytes() == raw


def exercise(fixture, mode, arch, disk, binaries):
    trusted = fixture / 'trusted'
    alternate = fixture / 'alternate'
    untrusted = fixture / 'untrusted'
    backup = fixture / 'Backup Folder'
    for folder in (trusted, alternate, untrusted, backup, fixture / 'dev', fixture / 'local-bin'):
        folder.mkdir(parents=True)
    executable(fixture / 'metadata-find', f'#!{sys.executable}\n' + METADATA_FIND)
    (fixture / 'boot').write_text('boot-fixture\n')
    (fixture / 'os-release').write_text('PRETTY_NAME="Fixture Linux 26.04"\nVERSION_ID=26.04\n')
    for name in (disk, disk + 'p1', 'sda', 'sda1'):
        (fixture / 'dev' / name).touch()

    bash_start = f'#!{BASH}\n'
    simulated_rust = bash_start + """[[ $1 == --version ]] || exit 91
printf '%s (uutils coreutils) 0.10.0\n' "${0##*/}"
"""
    for command, real in binaries.items():
        name = command
        folder = trusted
        rust_default = mode in ('prefixed', 'missing', 'old', 'untrusted', 'missing-probes', 'missing-stat')
        rust_default |= mode == 'mixed' and command in ('dd', 'mv', 'stat')
        if rust_default:
            executable(trusted / command, simulated_rust)
            name = 'gnu' + command
        if (mode == 'missing-probes' and command in ('stat', 'readlink') or
                mode == 'missing-stat' and command == 'stat'):
            continue
        if mode == 'missing' and command == 'sha256sum':
            continue
        if mode == 'old' and command == 'dd':
            executable(trusted / name, bash_start + "printf 'dd (GNU coreutils) 8.23\\n'\n")
            continue
        if mode == 'untrusted' and command in ('dd', 'install'):
            folder = untrusted
        if mode == 'mixed' and command == 'sort':
            # Standard GNU is outside the simulated default system directory.
            folder = alternate
        override = f'if [[ $1 == -m ]]; then printf "%s\\n" {arch}; exit; fi\n' if command == 'uname' else ''
        if mode == 'prefixed' and command == 'readlink':
            # v0.1.1 rejected an otherwise usable pair if this unrelated probe failed.
            override += 'if [[ $1 == -e && ${!#} == / ]]; then exit 1; fi\n'
        executable(folder / name, bash_start + override + stat_probe(command) + f'exec {shlex.quote(str(real))} "$@"\n')

    elevation = 'doas' if mode == 'mixed' else 'sudo'
    for name in ('findmnt', 'lsblk', 'flock', 'blockdev', elevation):
        executable(trusted / name, f'#!{sys.executable}\n' + LINUX_TOOLS)
    # Precede the usable escalation executable with an unsafe lookalike.
    executable(untrusted / 'sudo', bash_start + 'exit 96\n')
    for name in ('awk', 'find', 'gzip', 'cmp'):
        executable(trusted / name, bash_start + f'exec {shlex.quote(shutil.which(name))} "$@"\n')
    executable(trusted / 'bash', bash_start + f'exec {shlex.quote(BASH)} "$@"\n')
    app = linux_copy(APP)
    app = substitute(app, '/proc/sys/kernel/random/boot_id', '"$FIXTURE/boot"')
    app = substitute(app, '/etc/os-release /usr/lib/os-release', '"$FIXTURE/os-release"')
    app = substitute(substitute(app, '[[ -b', '[[ -f'), '[[ ! -b', '[[ ! -f')
    app_path = executable(fixture / 'goldenman', app)
    installer = substitute(linux_copy(INSTALLER), 'bin=/usr/local/bin', 'bin="$FIXTURE/local-bin"')
    installer = re.sub(r'^expected=[a-f0-9]{64}$', 'expected=' + hashlib.sha256(app.encode()).hexdigest(),
                       installer, flags=re.M)
    installer_path = executable(fixture / 'install.sh', installer)
    env = dict(os.environ, PATH=os.pathsep.join(map(str, (untrusted, trusted, alternate))),
               FIXTURE=str(fixture), FIXTURE_DISK=disk, XDG_STATE_HOME=str(fixture / 'state'),
               TERM='dumb', NO_COLOR='1')
    report = [str(app_path), '--check-dependencies']
    if mode in ('missing-probes', 'missing-stat'):
        probe = 'readlink' if mode == 'missing-probes' else 'stat'
        for args in (report, [str(installer_path), '--check']):
            output = shell(args, backup, env, status=1)
            require(output, f'Trusted GNU {probe} 8.24+ required')
            assert 'cmp' not in output and 'blockdev' not in output
        return
    if mode in ('missing', 'old', 'untrusted'):
        output = shell(report, backup, env, status=1)
        message = {
            'missing': 'GNU Coreutils 8.24+ executable unavailable',
            'old': '8.23',
            'untrusted': f'Untrusted executable rejected: {untrusted / "gnudd"}',
        }[mode]
        require(output, message, 'gnu-coreutils package')
        # Installer rejects missing SHA or untrusted install before processing the payload.
        installer_message = (
            f'Untrusted executable rejected: {untrusted / "gnuinstall"}' if mode == 'untrusted' else message
        )
        require(shell([str(installer_path), '--check'], backup, env, status=1),
                'Installer dependency resolution', installer_message)
        return
    resolved_mode = mode.upper()
    output = shell(report, backup, env)
    require(output, f'Runtime resolution mode: {resolved_mode}', 'Required tools are available.',
            f'elevation    {trusted / elevation}')
    if mode != 'standard':
        require(output, 'uutils/Rust', str(trusted / 'gnudd'))
    else:
        require(output, 'Default Coreutils implementation: GNU', str(trusted / 'dd'))
    if mode == 'mixed':
        require(output, str(alternate / 'sort'), str(trusted / 'gnumv'))
    require(shell([str(app_path), '--version'], backup, env), 'v.0.1.2')
    require(shell([str(app_path), '--help'], backup, env), 'Usage: goldenman')
    require(shell([str(app_path), '--build-info'], backup, env), 'GM-COMPAT-002', arch,
            f'Runtime resolution mode: {resolved_mode}', hashlib.sha256(app.encode()).hexdigest())
    require(shell(report, backup, dict(env, BAD_FINDMNT='1'), status=1), 'findmnt does not support')
    require(shell([str(app_path), '--build-info'], backup, dict(env, BAD_FINDMNT='1')),
            'findmnt does not support')
    dash = shell([str(app_path)], backup, env, '1\nb\n6\n')
    require(dash, 'SYSTEM DASHBOARD', 'STORAGE STATUS', 'SNAPSHOT LIBRARY', 'DELETE SNAPSHOT',
            'CREATE GOLDEN IMAGE', 'LIVE MONITOR', 'EXIT', str(fixture / 'dev' / disk), str(backup),
            'Fixture Linux 26.04', arch, 'ONLINE')
    check = shell([str(installer_path), '--check'], backup, env)
    require(check, 'Installer dependency resolution', 'Local release verified.', str(trusted / 'cmp'))
    target = fixture / 'local-bin' / 'goldenman'
    assert not target.exists() and not (fixture / 'privileged.log').exists()
    require(shell([str(installer_path)], backup, env), 'Installed:', 'v.0.1.2')
    assert target.read_bytes() == app_path.read_bytes()
    assert stat.S_IMODE(target.stat().st_mode) == 0o755
    require(shell([str(installer_path)], backup, env), 'This exact build is already installed.')
    target.write_text('fixture old build\n')
    require(shell([str(installer_path)], backup, env, status=1), 'A different goldenman exists.')
    require(shell([str(installer_path), '--replace'], backup, env), 'Rollback copy:', 'Installed:')
    rolls = list(target.parent.glob('goldenman.rollback.*'))
    assert len(rolls) == 1 and rolls[0].read_text() == 'fixture old build\n'
    assert target.read_bytes() == app_path.read_bytes()
    assert not list(target.parent.glob('.goldenman.install.*'))
    copy_and_checksum(app, fixture, env, bytes(range(251)) * 129 + b'odd tail')
    require((fixture / 'privileged.log').read_text(), str(trusted / ('dd' if mode == 'standard' else 'gnudd')))
    app_path.write_text('modified fixture\n')
    require(shell([str(installer_path), '--check'], backup, env, status=1), 'Payload checksum mismatch.')


def main():
    if os.geteuid() == 0:
        raise SystemExit('Run this suite as a regular user.')
    if not BASH:
        raise SystemExit('Bash 4.4+ is required.')
    assert resolver(APP) == resolver(INSTALLER), 'Update the embedded installer resolver from goldenman.'
    digest = hashlib.sha256((ROOT / 'goldenman').read_bytes()).hexdigest()
    assert f'expected={digest}\n' in INSTALLER
    core = re.search(r'^app_core=\((.*?)\)$', APP, re.M)[1].split()
    core += re.search(r'^installer_core=\((.*?)\)$', INSTALLER, re.M)[1].split()
    binaries = {name: gnubin(name) for name in sorted(set(core + ['readlink', 'stty', 'tr']))}
    shell(['-n', 'goldenman'], ROOT, os.environ)
    shell(['-n', 'install.sh'], ROOT, os.environ)
    with tempfile.TemporaryDirectory(prefix='goldenman-compat-') as scratch:
        temp = Path(scratch).resolve()
        trust = temp / 'trust'
        trust.mkdir()
        (trust / 'trusted').mkdir()
        (trust / 'untrusted').mkdir()
        executable(trust / 'metadata-find', f'#!{sys.executable}\n' + METADATA_FIND)
        launcher = f'#!{BASH}\n'
        for name in ('stat', 'readlink'):
            executable(trust / 'trusted' / name, launcher + stat_probe(name) + f'exec {shlex.quote(str(binaries[name]))} "$@"\n')
            executable(trust / 'untrusted' / ('gnu' + name), launcher + 'exit 96\n')
        unsafe = executable(trust / 'trusted' / 'gnustat', launcher + 'printf "unsafe executed" > "$FIXTURE/bad"\n')
        unsafe.chmod(0o775)
        target = executable(trust / 'trusted' / 'bad-target', launcher +
                            'printf "unsafe executed" > "$FIXTURE/bad"\n')
        target.chmod(0o777)
        (trust / 'trusted' / 'gnureadlink').symlink_to('bad-target')
        parent = trust / 'trusted' / 'unsafe-parent'
        parent.mkdir(mode=0o777)
        parent.chmod(0o777)
        executable(parent / 'tool', launcher + 'exit 96\n')
        (trust / 'trusted' / 'indirect').symlink_to('unsafe-parent/tool')
        executable(trust / 'trusted' / 'wrong-owner', launcher + 'exit 96\n')
        executable(trust / 'trusted' / 'cmp', launcher + 'exit 0\n')
        executable(trust / 'untrusted' / 'cmp', launcher + 'printf "unsafe executed" > "$FIXTURE/bad"\n')
        code = substitute(linux_copy(resolver(APP)), '  (( EUID == 0 )) || return 0', '  :') + r'''
gm_init_trust && [[ $gm_stat == "$FIXTURE/trusted/stat" && $gm_readlink == "$FIXTURE/trusted/readlink" ]] || exit 2
[[ $(gm_trusted_command cmp) == "$FIXTURE/trusted/cmp" ]] || exit 3
gm_prepare_root_path && [[ $PATH == "$FIXTURE/trusted" ]] || exit 8
for name in gnustat gnureadlink wrong-owner unsafe-parent/tool indirect ../trusted/cmp; do
  if gm_trusted_path "$FIXTURE/trusted/$name"; then exit 4; fi
done
[[ ! -e $FIXTURE/bad ]] || exit 5
gm_supported_version 8.24 || exit 6
if gm_supported_version 8.23; then exit 7; fi
'''
        shell(['-c', code], trust, dict(os.environ, FIXTURE=str(trust),
              PATH=os.pathsep.join(map(str, (trust / 'untrusted', trust / 'trusted')))))
        print('PASS: shared resolver, syntax and trusted-path rejection', flush=True)
        for mode, arch, disk in (
            ('standard', 'riscv64', 'mmcblk2'),
            ('prefixed', 'aarch64', 'nvme0n1'),
            ('mixed', 'x86_64', 'nvme0n1'),
            ('missing-probes', 'aarch64', 'nvme0n1'),
            ('missing-stat', 'x86_64', 'nvme0n1'),
            ('missing', 'aarch64', 'nvme0n1'),
            ('old', 'x86_64', 'nvme0n1'),
            ('untrusted', 'aarch64', 'nvme0n1'),
        ):
            exercise(temp / mode, mode, arch, disk, binaries)
            print(f'PASS: {mode} ({arch} simulated Linux)', flush=True)
    print(f'GNU regular-file operations ran natively on {platform.system()} {platform.machine()}.')


if __name__ == '__main__':
    main()
