#!/usr/bin/env python3
import base64
import hashlib
import json
import os
import stat

HOST_NAME = 'com.ytdlp_chrome.host'


def extension_id_from_key(key_b64):
    der = base64.b64decode(key_b64)
    digest = hashlib.sha256(der).digest()
    chars = []
    for byte in digest[:16]:
        chars.append(chr(ord('a') + (byte >> 4)))
        chars.append(chr(ord('a') + (byte & 0x0F)))
    return ''.join(chars)


def native_messaging_dir():
    return os.path.expanduser(
        '~/Library/Application Support/Google/Chrome/NativeMessagingHosts'
    )


def install():
    project_dir = os.path.dirname(os.path.abspath(__file__))

    with open(os.path.join(project_dir, 'manifest.json'), encoding='utf-8') as fh:
        extension_manifest = json.load(fh)
    extension_id = extension_id_from_key(extension_manifest['key'])

    host_script = os.path.join(project_dir, 'native_host', 'host.py')
    st = os.stat(host_script)
    os.chmod(host_script, st.st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)

    host_manifest = {
        'name': HOST_NAME,
        'description': 'Native messaging host for YouTube Transcript Downloader',
        'path': host_script,
        'type': 'stdio',
        'allowed_origins': [f'chrome-extension://{extension_id}/'],
    }

    target_dir = native_messaging_dir()
    os.makedirs(target_dir, exist_ok=True)
    target_path = os.path.join(target_dir, f'{HOST_NAME}.json')
    with open(target_path, 'w', encoding='utf-8') as fh:
        json.dump(host_manifest, fh, indent=2)

    print(f'Extension ID: {extension_id}')
    print(f'Installed native messaging host manifest to: {target_path}')
    print(f'Host script: {host_script}')


if __name__ == '__main__':
    install()
