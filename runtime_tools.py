"""Provision the video and JavaScript tools missing from a local checkout."""

import base64
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import platform
import re
import shutil
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory
from urllib.request import urlopen
import zipfile


WINDOWS_FFMPEG = "https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip"
NPM_REGISTRY = "https://registry.npmjs.org/"


def prepend_path(directory):
    directory = str(directory)
    path = os.environ.get("PATH", "")
    if directory not in path.split(os.pathsep):
        os.environ["PATH"] = directory + os.pathsep + path


def download(url, target):
    with urlopen(url, timeout=45) as response, target.open("wb") as output:
        shutil.copyfileobj(response, output, length=1024 * 1024)


def install_windows_ffmpeg(directory):
    """Install the same portable build as the Windows desktop installer."""
    directory.mkdir(parents=True, exist_ok=True)
    names = ("ffmpeg.exe", "ffprobe.exe")
    print("Downloading portable FFmpeg and FFprobe...", flush=True)
    with TemporaryDirectory(dir=directory) as temporary:
        stage = Path(temporary)
        archive = stage / "ffmpeg.zip"
        curl = shutil.which("curl.exe")
        if curl:
            subprocess.run(
                [curl, "--fail", "--silent", "--show-error", "--location", "--proto", "=https",
                 "--connect-timeout", "15", "--max-time", "300", "--output", str(archive), WINDOWS_FFMPEG],
                check=True,
            )
        else:
            download(WINDOWS_FFMPEG, archive)
        with zipfile.ZipFile(archive) as package:
            for name in names:
                member, = (item for item in package.namelist() if PurePosixPath(item).name == name)
                with package.open(member) as source, (stage / name).open("wb") as output:
                    shutil.copyfileobj(source, output)
        for name in names:
            (stage / name).replace(directory / name)


def supported_javascript():
    for name, minimum in (("deno", (2, 3)), ("node", (22, 0))):
        executable = shutil.which(name)
        if not executable:
            continue
        try:
            version = subprocess.check_output([executable, "--version"], text=True, timeout=10, stderr=subprocess.DEVNULL)
        except (OSError, subprocess.SubprocessError):
            continue
        match = re.search(r"^(?:deno\s+|v)?(\d+)\.(\d+)", version)
        if match and tuple(map(int, match.groups())) >= minimum:
            return True
    return False


def install_deno(directory):
    arch = {"amd64": "x64", "x86_64": "x64", "arm64": "arm64", "aarch64": "arm64"}.get(platform.machine().lower())
    if not arch or sys.platform not in ("win32", "darwin", "linux"):
        raise RuntimeError("No portable Deno package for this platform")
    package = f"{sys.platform}-{arch}" + ("-glibc" if sys.platform == "linux" else "")
    name = "deno.exe" if sys.platform == "win32" else "deno"
    with urlopen(f"{NPM_REGISTRY}@deno%2F{package}/latest", timeout=20) as response:
        release = json.load(response)
    url = release["dist"]["tarball"]
    algorithm, expected = release["dist"]["integrity"].split("-", 1)
    if not url.startswith(NPM_REGISTRY) or algorithm != "sha512":
        raise RuntimeError("Unexpected Deno package source or checksum")
    print(f"Downloading Deno {release['version']} for YouTube support...", flush=True)
    with TemporaryDirectory(dir=directory) as temporary:
        stage = Path(temporary)
        archive = stage / "deno.tgz"
        download(url, archive)
        checksum = hashlib.sha512()
        with archive.open("rb") as source:
            for chunk in iter(lambda: source.read(1024 * 1024), b""):
                checksum.update(chunk)
        if checksum.digest() != base64.b64decode(expected, validate=True):
            raise RuntimeError("Deno package checksum did not match")
        with tarfile.open(archive, mode="r:gz") as package_file:
            member = package_file.getmember(f"package/{name}")
            if not member.isfile():
                raise RuntimeError("Deno executable is missing")
            with package_file.extractfile(member) as source, (stage / name).open("wb") as output:
                shutil.copyfileobj(source, output)
        (stage / name).chmod(0o755)
        (stage / name).replace(directory / name)
