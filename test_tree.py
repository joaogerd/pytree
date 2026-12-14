import json
import os
from pathlib import Path
import importlib.machinery
import importlib.util
import io
from contextlib import redirect_stdout, redirect_stderr
from types import SimpleNamespace
from unittest.mock import patch
import sys

import pytest

SCRIPT = Path(__file__).with_name('tree')


loader = importlib.machinery.SourceFileLoader('tree_cli', str(SCRIPT))
spec = importlib.util.spec_from_loader(loader.name, loader)
cli = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = cli
loader.exec_module(cli)


def run(root, *args, code=0):
    stdout, stderr = io.StringIO(), io.StringIO()
    with patch.object(sys, 'argv', [str(SCRIPT), str(root), *args]), redirect_stdout(stdout), redirect_stderr(stderr):
        try:
            result = cli.main()
        except SystemExit as exc:
            result = exc.code
    p = SimpleNamespace(returncode=result, stdout=stdout.getvalue(), stderr=stderr.getvalue())
    assert p.returncode == code, (p.stdout, p.stderr)
    return p


@pytest.fixture
def project(tmp_path):
    for name in ('Data/background', 'Data/observations', 'scripts', 'empty', '.git', '.hidden', 'ignored', 'nested'):
        (tmp_path/name).mkdir(parents=True)
    for name, content in {
        'Data/background/state.nc': b'x'*1200,
        'Data/observations/obs.nc4': b'y'*2000,
        'scripts/run.sh': b'echo hi',
        'README.md': b'readme',
        '.hidden/file': b'hidden',
        'ignored/file.nc': b'ignore',
        'nested/drop.log': b'log',
        'nested/keep.log': b'keep',
        'nested/.gitignore': b'!keep.log\n',
        '.gitignore': b'ignored/\n*.log\n!nested/\n',
        '[literal].txt': b'literal',
    }.items():
        (tmp_path/name).write_bytes(content)
    (tmp_path/'Data'/'loop').symlink_to(tmp_path, target_is_directory=True)
    (tmp_path/'broken').symlink_to('missing')
    (tmp_path/'Data'/'background'/'state.nc').chmod(0o640)
    return tmp_path


def nodes(data):
    result = []
    def visit(item):
        result.append(item)
        for child in item.get('children', []):
            visit(child)
    visit(data['tree'])
    return result


def names(data):
    return {n['name'] for n in nodes(data)}


def test_help_and_version(project):
    help_text = run(project, '--help').stdout
    for flag in ['--size', '--human-readable', '--date', '--permissions', '--full-path', '--pattern', '--gitignore', '--summary', '--no-icons', '--no-color', '--json', '--markdown']:
        assert flag in help_text
    assert run(project, '--version').stdout.strip() == 'tree 0.3.0'


def test_default_and_links(project):
    result = run(project, '--json')
    data = json.loads(result.stdout)
    assert {'loop','broken','[literal].txt','state.nc'} <= names(data)
    assert '.hidden' not in names(data)
    link = next(n for n in nodes(data) if n['name']=='loop')
    assert link['type']=='symlink' and 'children' not in link


def test_directories_only(project):
    data=json.loads(run(project,'-d','--json').stdout)
    assert all(n['type'] in ('directory','symlink') for n in nodes(data))
    assert 'loop' in names(data) and 'broken' not in names(data)


@pytest.mark.parametrize('depth,expected', [('0',False),('1',False),('2',False),('3',True)])
def test_depth(project, depth, expected):
    data=json.loads(run(project,'-L',depth,'--json').stdout)
    assert ('state.nc' in names(data)) == expected


def test_patterns_and_summary(project):
    data=json.loads(run(project,'-P','*.nc*','-I','ignored','-H','--summary','--json').stdout)
    assert names(data)=={project.name,'Data','background','observations','state.nc','obs.nc4'}
    assert data['summary']['files']==2
    assert data['summary']['directories']==3
    assert data['summary']['total_bytes']==3200
    assert data['summary']['total_human']=='3.20 KB'


def test_multiple_patterns(project):
    data=json.loads(run(project,'-P','*.nc','-P','*.sh','-I','ignored','--json').stdout)
    assert {'state.nc','run.sh'} <= names(data)
    assert 'obs.nc4' not in names(data)


def test_gitignore(project):
    data=json.loads(run(project,'-a','--gitignore','--json').stdout)
    assert not {'ignored','drop.log','.git'} & names(data)
    assert {'keep.log','.hidden','.gitignore'} <= names(data)
    data=json.loads(run(project/'nested','--gitignore','--json').stdout)
    assert 'drop.log' not in names(data) and 'keep.log' in names(data)


def test_metadata(project):
    data=json.loads(run(project,'-H','-D','-p','-f','--json').stdout)
    file=next(n for n in nodes(data) if n['name']=='state.nc')
    assert file['size_bytes']==1200 and file['size_human']=='1.20 KB'
    assert file['permissions']=='-rw-r-----'
    assert 'T' in file['modified'] and Path(file['path']).is_absolute()


def test_text_and_markdown(project):
    text=run(project,'--no-icons','--no-color','-L','1').stdout
    assert '📁' not in text and '\x1b' not in text and '[literal].txt' in text
    (project/'```file').touch()
    md=run(project,'--markdown','--summary','-L','1').stdout
    assert '````text' in md and '## Resumo' in md


def test_invalid(project):
    run(project,'-L','-1',code=2)
    run(project,'--json','--markdown',code=2)
    run(project/'missing',code=2)


def test_summary_without_size(project):
    data=json.loads(run(project,'--summary','-P','*.nc4','--json').stdout)
    assert data['summary']['total_bytes']==2000
    assert 'size_bytes' not in next(n for n in nodes(data) if n['name']=='obs.nc4')


def test_directories_pattern(project):
    data=json.loads(run(project,'-d','-P','background','--json').stdout)
    assert names(data)=={project.name,'Data','background'}


def test_permission_error_continues(project):
    original = cli.os.scandir
    def restricted(path):
        if Path(path) == project/'Data'/'background':
            raise PermissionError('simulated permission denied')
        return original(path)
    with patch.object(cli.os,'scandir',restricted):
        result=run(project,'--json','--summary',code=1)
    data=json.loads(result.stdout)
    assert 'obs.nc4' in names(data) and 'state.nc' not in names(data)
    assert data['summary']['errors']==1 and 'simulated permission denied' in result.stderr
