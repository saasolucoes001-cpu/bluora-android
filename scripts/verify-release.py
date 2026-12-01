#!/usr/bin/env python3
"""Audit the real APK, not its descriptor. Does not upload or install anything."""
import argparse
import hashlib
import json
import pathlib
import re
import subprocess

CERTIFICATE = '650f032698a064407ddd1a58578a6b2b5422bd38c6729ae92ce5352a6e571f67'
ALLOWED_PERMISSIONS = {
    'android.permission.' + name for name in (
        'INTERNET', 'REQUEST_INSTALL_PACKAGES', 'ACCESS_NETWORK_STATE', 'POST_NOTIFICATIONS',
        'USE_FULL_SCREEN_INTENT', 'CAMERA', 'RECORD_AUDIO', 'MODIFY_AUDIO_SETTINGS',
        'ACCESS_COARSE_LOCATION', 'ACCESS_FINE_LOCATION', 'WAKE_LOCK', 'RECEIVE_BOOT_COMPLETED',
        'FOREGROUND_SERVICE')
} | {'com.google.android.c2dm.permission.RECEIVE', 'br.com.rbwone.web.DYNAMIC_RECEIVER_NOT_EXPORTED_PERMISSION'}


def inspect(signature, badging, version, version_code):
    certificates = re.findall(r'^Signer #\d+ certificate SHA-256 digest: ([a-f0-9]{64})$', signature, re.M)
    if certificates != [CERTIFICATE] or 'Verifies' not in signature.splitlines():
        raise ValueError('APK sem assinatura de produção válida ou com assinantes inesperados.')
    if 'Verified using v2 scheme (APK Signature Scheme v2): true' not in signature:
        raise ValueError('APK precisa preservar a proteção integral APK Signature Scheme v2.')
    expected = f"package: name='br.com.rbwone.web' versionCode='{version_code}' versionName='{version}'"
    if not badging.startswith(expected + ' ') or 'application-debuggable' in badging:
        raise ValueError('Pacote, versão, código ou modo debug inválido.')
    target = re.search(r"^targetSdkVersion:'(\d+)'$", badging, re.M)
    if not target or int(target[1]) < 35:
        raise ValueError('targetSdk inferior ao mínimo revisado (35).')
    permissions = set(re.findall(r"^uses-permission(?:-sdk-\d+)?: name='([^']+)'", badging, re.M))
    unexpected = permissions - ALLOWED_PERMISSIONS
    if unexpected:
        raise ValueError('Permissões não revisadas: ' + ', '.join(sorted(unexpected)))
    return {'packageName': 'br.com.rbwone.web', 'versionName': version, 'versionCode': version_code,
            'certificateSha256': CERTIFICATE, 'targetSdk': int(target[1]), 'permissions': sorted(permissions),
            'signatureVerified': True, 'playProtectVerdict': 'not_measured'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--apk', required=True, type=pathlib.Path)
    parser.add_argument('--build-tools', required=True, type=pathlib.Path)
    parser.add_argument('--version', required=True)
    parser.add_argument('--version-code', required=True, type=int)
    args = parser.parse_args()
    signature = subprocess.check_output([str(args.build_tools / 'apksigner'), 'verify', '--verbose', '--print-certs', str(args.apk)], text=True)
    badging = subprocess.check_output([str(args.build_tools / 'aapt'), 'dump', 'badging', str(args.apk)], text=True)
    report = inspect(signature, badging, args.version, args.version_code)
    with args.apk.open('rb') as source:
        report['sha256'] = hashlib.file_digest(source, 'sha256').hexdigest()
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
