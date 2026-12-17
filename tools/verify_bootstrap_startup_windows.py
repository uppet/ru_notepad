#!/usr/bin/env python3
"""Fail fast on post-link Windows startup, without issuing product acceptance."""
import argparse
import os
from pathlib import Path
import platform
import shutil
import sys
from unittest.mock import patch

import windows_ci as ci
from bootstrap_provenance import require
from gui_instance_tabs import _copy_runtime, isolated_settings
from verify_bootstrap_editor_windows import DLLS, ROOT, read_json, verify_identity


def verify(config_path, output):
    require(sys.platform == 'win32' and platform.machine() in ('AMD64', 'x86_64'),
            'native Windows x64 startup testing required')
    output = output.absolute()
    require(not output.exists() and not any(p.is_symlink() for p in output.parents),
            'fresh unlinked startup evidence directory required')
    require(not output.is_relative_to(ROOT), 'startup evidence must not dirty pinned source')
    output.mkdir(parents=True)
    report = {'schema': 'ru-notepad-bootstrap-startup-smoke-v1',
              'status': 'failed', 'phase': 'validate-runtime', 'phases': [],
              'github_run_id': os.environ.get('GITHUB_RUN_ID'),
              'github_run_attempt': os.environ.get('GITHUB_RUN_ATTEMPT')}
    report_path = output / 'startup-smoke.json'

    def save():
        temp = output / 'startup-smoke.tmp'
        ci.save_json(temp, report)
        temp.replace(report_path)

    save()
    try:
        config = read_json(config_path)
        app = read_json(config['app_receipt'])
        dependencies = read_json(config['dependencies_receipt'])
        require(app.get('schema') == 'ru-notepad-bootstrap-llvm-build-v1'
                and app.get('status') == 'built-not-runtime-accepted-not-publishable'
                and app.get('entry_source') == 'src/main.ru', 'expected the new link receipt')
        require(dependencies.get('schema') == 'ru-notepad-bootstrap-dependencies-v1'
                and dependencies.get('status') == 'built-not-runtime-accepted',
                'expected the native dependency build receipt')
        require(dependencies['app_source'] == app['source_pins']['app_source'] and
                dependencies['source_sha256'] == app['source_sha256']['app_source'],
                'link and dependency source identities differ')
        proof = Path(config['app_receipt']).parent / 'compile-proof.json'
        require(ci.sha(proof) == app['compile_proof_sha256'], 'link proof hash differs')
        files = {'ru_notepad.exe': app['final_binary'],
                 **{name: dependencies['binaries'][name] for name in DLLS}}
        report['source_pins'] = app['source_pins']
        report['compile_proof_sha256'] = app['compile_proof_sha256']
        hashes = {name: files[name]['sha256'] for name in files}
        runtime = output / 'linked'
        runtime.mkdir()
        for name, record in files.items():
            source = verify_identity(record)
            shutil.copyfile(source, runtime / name)
            require(ci.sha(runtime / name) == hashes[name], 'staged runtime bytes differ')

        report['runtime_sha256'] = hashes
        save()
        api = ci.Windows()
        expected = 'post-link 启动 😀\r\nexact bytes\n'.encode('utf-8')
        source = output / 'startup.txt'
        source.write_bytes(expected)
        log_dir = output / 'logs'
        log_dir.mkdir()

        for phase, overrides in (('normal', {}), ('rejected-preferences', {
                'RU_NOTEPAD_RECENT_TEST_KEY': 'invalid/slash'})):
            report['phase'] = phase
            save()
            binary_dir = output / phase
            _copy_runtime(runtime, binary_dir, hashes)
            progress = {'file_opened_byte_exact': False}

            def open_exact(process, hwnd):
                ci.wait_gui(api, process, lambda: (
                    api.text(hwnd) == source.name + ' · ru_notepad' and
                    api.scalar(api.editor(hwnd), 2006) == len(expected) and
                    api.editor_bytes(hwnd) == expected),
                    'post-link file did not open byte-exactly', timeout=10)
                api.responsive(hwnd)
                progress['file_opened_byte_exact'] = True
                return progress

            with isolated_settings(), patch.dict(os.environ, overrides):
                row = ci.run_gui(api, binary_dir, log_dir, name='startup-' + phase,
                                 arguments=('--multi-instance', source),
                                 exercise=open_exact, log_prefix='startup-' + phase)
            report['phases'].append({**progress, **row})
            save()
            require(row['passed'] is True and row.get('exit_code') == 0
                    and row.get('cleanup_killed') is False and progress['file_opened_byte_exact'],
                    'post-link launch failed: ' + phase + ': ' + row.get('error', 'incomplete lifecycle'))
        report.update(status='passed', phase='complete')
    except Exception as exc:
        report['error'] = str(exc)
        raise
    finally:
        save()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    verify(args.config, args.output)
