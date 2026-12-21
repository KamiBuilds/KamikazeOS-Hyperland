"""Install only the Spotifyd executable from a verified upstream Linux release."""
import hashlib
import io
import json
import os
from pathlib import Path
import platform
import re
import subprocess
import sys
import tarfile
import tempfile
from urllib.request import Request, urlopen

TAG = 'v0.4.2'
API = 'https://api.github.com/repos/Spotifyd/spotifyd/releases/tags/' + TAG
LIMIT = 64 * 1024 * 1024


def download(url, limit):
    request = Request(url, headers={'User-Agent':'KamikazeOS-cassette'})
    with urlopen(request, timeout=60) as response:
        data = response.read(limit + 1)
    if len(data) > limit:
        raise ValueError('Release file exceeds size limit')
    return data


def executable(arch):
    if arch not in ('x86_64','aarch64'):
        raise ValueError('No supported release for ' + arch)
    release = json.loads(download(API, 2 * 1024 * 1024))
    if release['tag_name'] != TAG or release.get('draft'):
        raise ValueError('Unexpected release')
    name = f'spotifyd-linux-{arch}-default.tar.gz'
    asset = next((x for x in release['assets'] if x['name']==name), None)
    if not asset:
        raise ValueError('Missing release asset: ' + name)
    digest = asset.get('digest') or ''
    if not re.fullmatch('sha256:[0-9a-f]{64}', digest):
        raise ValueError('GitHub did not provide a SHA-256 digest')
    link = f'https://github.com/Spotifyd/spotifyd/releases/download/{TAG}/{name}'
    if asset['browser_download_url'].lower() != link.lower():
        raise ValueError('Unexpected release URL')
    data = download(asset['browser_download_url'], LIMIT)
    if 'sha256:' + hashlib.sha256(data).hexdigest() != digest:
        raise ValueError('Release checksum mismatch')
    with tarfile.open(fileobj=io.BytesIO(data), mode='r:gz') as archive:
        for member in archive:
            if member.isfile() and Path(member.name).name=='spotifyd' and 0 < member.size <= LIMIT:
                return archive.extractfile(member).read()
    raise ValueError('No Spotifyd executable found')


def install(target):
    data = executable(platform.machine())
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as folder:
        tmp = Path(folder)/'spotifyd'
        tmp.write_bytes(data)
        tmp.chmod(0o700)
        subprocess.run([tmp,'--version'], check=True, timeout=10)
        os.replace(tmp,target)


if __name__ == '__main__':
    try:
        install(Path(sys.argv[1]))
    except (OSError,ValueError,KeyError,tarfile.TarError,subprocess.SubprocessError) as exc:
        sys.exit('Spotifyd release install failed: '+str(exc))
