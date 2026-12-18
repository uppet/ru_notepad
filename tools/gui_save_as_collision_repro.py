"""Run a real Save As overwrite challenge on disposable files, using the accepted Windows package."""
from __future__ import annotations

import argparse
import ctypes
from ctypes import wintypes
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import tempfile
from zipfile import ZipFile

import windows_ci as ci
from gui_instance_tabs import _copy_runtime, _post_command, _tabs, _wait, _wait_ready, isolated_settings

BASE_RUN = 49997491131
BASE_ARTIFACT = 17096537170
BASE_COMMIT = 'ae5ca6d56607fe1fc11fabbc16e39e4b13f9b80f'
WRAPPER_SHA = '21c53eb51343645a8e4370f0bcde3e675ff4df6f3c2e982217a80af0023dc5d9'


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def unpack(archive, output):
    data = archive.read_bytes()
    require(sha256(data).hexdigest() == WRAPPER_SHA, 'unexpected Actions wrapper identity')
    with ZipFile(BytesIO(data)) as wrapper:
        [inner] = [name for name in wrapper.namelist() if name.endswith('.zip')]
        [receipt] = [name for name in wrapper.namelist() if name.endswith('.receipt.json')]
        package = wrapper.read(inner)
        accepted = json.loads(wrapper.read(receipt))
    inner_hash = sha256(package).hexdigest()
    require(accepted['schema'] == 'ru-notepad-bootstrap-preview-package-receipt-v1',
            'wrong package receipt schema')
    require(inner_hash == accepted['zip']['sha256'], 'inner ZIP does not match receipt')
    hashes = accepted['runtime_sha256']
    names = set(ci.portable.RUNTIME_NAMES)
    require(set(hashes) == names, 'receipt does not identify exactly the four runtime files')
    output.mkdir()
    with ZipFile(BytesIO(package)) as runtime:
        for name in sorted(names):
            image = runtime.read(name)
            require(sha256(image).hexdigest() == hashes[name], f'{name} does not match receipt')
            (output / name).write_bytes(image)
    return {'run': BASE_RUN, 'artifact': BASE_ARTIFACT, 'commit': BASE_COMMIT,
            'wrapper_sha256': WRAPPER_SHA, 'zip_sha256': inner_hash, 'runtime_sha256': hashes}


def set_types(api):
    api.user.GetParent.argtypes = [wintypes.HWND]
    api.user.GetParent.restype = wintypes.HWND
    api.user.GetDlgCtrlID.argtypes = [wintypes.HWND]
    api.user.GetDlgCtrlID.restype = ctypes.c_int
    callback = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    api.user.EnumChildWindows.argtypes = [wintypes.HWND, callback, wintypes.LPARAM]
    api.user.EnumChildWindows.restype = wintypes.BOOL
    return callback


def children(api, proc, hwnd, callback, *, get_text=True):
    handles = []
    @callback
    def visit(child, _):
        if api.user.IsWindowVisible(child):
            handles.append(int(child))
        return True
    api.user.EnumChildWindows(hwnd, visit, 0)
    api.verify_owned_handles(proc.pid, hwnd, *handles)
    result = []
    for child in handles:
        buf = ctypes.create_unicode_buffer(128)
        api.user.GetClassNameW(child, buf, len(buf))
        parent = api.user.GetParent(child)
        result.append({'hwnd': child, 'class': buf.value, 'id': api.user.GetDlgCtrlID(child),
                       'parent_id': api.user.GetDlgCtrlID(parent) if parent else None,
                       **({'text': api.text(child)} if get_text and buf.value in ('Button', 'Static', 'Edit') else {})})
    return result


def click(api, proc, handle):
    api.verify_owned_handles(proc.pid, handle)
    require(api.user.PostMessageW(handle, 0xF5, 0, 0), 'dialog button click failed')


def modal(api, proc, choose, label, observations, cb, *, exclude=()):
    result = []
    def find():
        for handle, cls, visible in api.windows(proc.pid):
            if cls != '#32770' or not visible or handle in exclude:
                continue
            try:
                api.verify_owned_handles(proc.pid, handle)
                title = api.text(handle)
                nodes = children(api, proc, handle, cb)
            except RuntimeError as exc:
                if 'invalid, hidden, or belongs to another process' in str(exc):
                    continue  # A transient owned HWND closed while enumerating; no input sent.
                raise
            observations[label] = {'title': title, 'nodes': nodes}
            match = choose(title, nodes)
            if match:
                result.append((handle, match))
                return True
        return False
    _wait(api, proc, find, label, timeout=12, dialogs=True)
    return result[0]


def activate(api, hwnd, wanted):
    for _ in range(_tabs(api, hwnd)):
        if api.editor_bytes(hwnd) == wanted:
            return api.editor(hwnd)
        api.command(hwnd, 112)
    raise RuntimeError(f'Could not activate expected synthetic buffer: {wanted!r}')


def snapshot(api, hwnd):
    rows = []
    for _ in range(_tabs(api, hwnd)):
        rows.append({'title': api.text(hwnd), 'bytes_hex': api.editor_bytes(hwnd).hex(),
                     'dirty': bool(api.scalar(api.editor(hwnd), 2159))})
        api.command(hwnd, 112)
    return rows


def exercise(api, proc, hwnd, root, record):
    callback = set_types(api)
    observations = record.setdefault('observations', {})
    a, b = (root / x for x in ('synthetic-a.txt', 'synthetic-b.txt'))
    a_base, b_base = a.read_bytes(), b.read_bytes()

    def edit(original, prefix):
        editor = activate(api, hwnd, original)
        api.scalar(editor, 2160, 0, 0)  # SCI_SETSEL, numeric offsets only
        require(api.user.PostMessageW(editor, 0x0102, prefix[0], 1), 'WM_CHAR failed')
        _wait(api, proc, lambda: api.editor_bytes(hwnd) == prefix + original
              and api.scalar(editor, 2159) == 1, 'synthetic edit not committed')
        return prefix + original

    _wait_ready(api, proc, hwnd, 3, 'blank tab and two disposable files', observations)
    a_draft, b_draft = edit(a_base, b'A'), edit(b_base, b'B')
    record['before'] = {'tabs': snapshot(api, hwnd),
                        'a_disk_hex': a_base.hex(), 'b_disk_hex': b_base.hex()}
    activate(api, hwnd, a_draft)
    _post_command(api, hwnd, 104)  # real File → Save As command routing

    def file_picker(title, nodes):
        edit_controls = [n for n in nodes if n['class'] == 'Edit'
                         and (n['id'] in (1148, 1152) or n['parent_id'] == 1148
                              or (n['id'] == 1001 and n.get('text') in (a.stem, a.name)))]
        save = [n for n in nodes if n['class'] == 'Button' and n['id'] == 1]
        if len(edit_controls) == len(save) == 1:
            return edit_controls[0]['hwnd'], save[0]['hwnd']
        return None

    picker, (field, save) = modal(api, proc, file_picker, 'real file picker', observations, callback)
    name = str(b.resolve())
    api.scalar(field, 0x00B1, 0, -1)  # EM_SETSEL, select prefilled basename
    for character in name:
        api.scalar(field, 0x0102, ord(character), 1)  # WM_CHAR triggers the shell's edit notifications
    record['file_picker_selected_target'] = api.text(field)
    require(record['file_picker_selected_target'] == name, 'file picker did not retain fixture destination')
    click(api, proc, save)

    def overwrite(title, nodes):
        confirmation = 'confirm save as' in title.casefold()
        texts = [n['text'].casefold() for n in nodes if n.get('text')]
        confirmation |= any('already exists' in t for t in texts)
        # Confirmation is independently attested; never click an OK in an
        # unrelated error or select a different destination.
        yes = [n['hwnd'] for n in nodes if n['class'] == 'Button' and (
            n['id'] == 6 or n.get('text', '').replace('&', '').strip().casefold() == 'yes')]
        no = [n['hwnd'] for n in nodes if n['class'] == 'Button' and (
            n['id'] == 7 or n.get('text', '').replace('&', '').strip().casefold() == 'no')]
        return yes[0] if confirmation and len(yes) == len(no) == 1 else None

    confirmation, yes = modal(api, proc, overwrite, 'native overwrite confirmation', observations,
                              callback, exclude=(picker,))
    require(confirmation != picker, 'file picker and overwrite dialog were not distinct')
    record['native_overwrite_confirmed'] = True
    click(api, proc, yes)
    _wait(api, proc, lambda: not api.user.IsWindowVisible(picker)
          and not api.user.IsWindowVisible(confirmation), 'native dialogs dismissed', dialogs=True)

    def settled():
        if b.read_bytes() != b_base:
            return True
        for handle, cls, visible in api.windows(proc.pid):
            if cls != '#32770' or not visible:
                continue
            nodes = children(api, proc, handle, callback)
            observations['post-confirmation app modal'] = {'title': api.text(handle), 'nodes': nodes}
            buttons = [n for n in nodes if n['id'] == 1 and n['class'] == 'Button']
            if len(buttons) == 1:
                click(api, proc, buttons[0]['hwnd'])
                return True
        return False
    try:
        _wait(api, proc, settled, 'file changed or app declined', timeout=8, dialogs=True)
    except RuntimeError as exc:
        if not str(exc).startswith('Timed out:'):
            raise
        record['settle_timeout'] = True

    _wait_ready(api, proc, hwnd, 3, 'save attempt ended', observations)
    a_disk, b_disk = a.read_bytes(), b.read_bytes()
    tabs = snapshot(api, hwnd)
    record['after'] = {'tabs': tabs, 'a_disk_hex': a_disk.hex(), 'b_disk_hex': b_disk.hex()}
    occupied = [row for row in tabs if b.name in row['title']]
    record['classification'] = 'unexpected'
    if (a_disk, b_disk) == (a_base, a_draft) and len(occupied) == 2:
        buffers = {(row['bytes_hex'], row['dirty']) for row in occupied}
        if buffers == {(a_draft.hex(), False), (b_draft.hex(), True)}:
            record['classification'] = 'confirmed_two_tabs_and_destination_overwrite'
    elif a_disk == a_base and b_disk == b_base and sorted(map(repr, tabs)) == sorted(map(repr, record['before']['tabs'])) and not record.get('settle_timeout'):
        record['classification'] = 'refused_with_app_dialog_and_state_preserved'

    # Restore only this harness's unsaved edits so the app can exit normally.
    for _ in range(3):
        editor = api.editor(hwnd)
        if api.scalar(editor, 2159):
            api.command(hwnd, 201)
            require(api.scalar(editor, 2159) == 0, 'could not clear harness dirty state')
        api.command(hwnd, 112)
    return {}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archive', type=Path, required=True)
    parser.add_argument('--evidence', type=Path, required=True)
    opts = parser.parse_args()
    opts.evidence.mkdir(parents=True, exist_ok=True)
    record = {'schema': 'ru-notepad-save-as-collision-reproduction-v1'}
    try:
        with tempfile.TemporaryDirectory(prefix='ru-save-as-only-fixtures-') as directory, isolated_settings():
            root = Path(directory)
            runtime = root / 'runtime'
            record['baseline'] = unpack(opts.archive, runtime)
            for name, data in [('synthetic-a.txt', b'Disk A\r\n'), ('synthetic-b.txt', b'Disk B\r\n')]:
                (root / name).write_bytes(data)
            target = root / 'case'
            _copy_runtime(runtime, target, record['baseline']['runtime_sha256'])
            api = ci.Windows()
            def with_failure_disk_evidence(proc, hwnd):
                try:
                    return exercise(api, proc, hwnd, root, record)
                finally:
                    record['observed_fixture_files_hex'] = {
                        p.name: p.read_bytes().hex() for p in root.iterdir() if p.is_file()
                    }
            row = ci.run_gui(api, target, opts.evidence, name='exact-main-save-as-collision',
                             arguments=('--multi-instance', root / 'synthetic-a.txt', root / 'synthetic-b.txt'),
                             exercise=with_failure_disk_evidence,
                             log_prefix='exact-main-save-as-collision')
            record['gui'] = row
            require(row.get('passed') is True, row.get('error', 'GUI did not finish'))
            require(record['classification'] != 'unexpected', 'observations do not establish the outcome')
            print('SAVE_AS_CLASSIFICATION=' + record['classification'])
    finally:
        ci.save_json(opts.evidence / 'save-as-collision.json', record)


if __name__ == '__main__':
    main()
