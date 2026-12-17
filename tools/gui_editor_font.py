"""Focused acceptance through the actual Windows editor and its owned ChooseFont dialog."""
from __future__ import annotations

import argparse
import ctypes
from ctypes import wintypes
import os
from pathlib import Path
import tempfile

import windows_ci as ci
from gui_instance_tabs import _copy_runtime, _post_command, _wait, isolated_settings

CHOOSE, RESET, NEW, NEXT_TAB, UNDO = 806, 807, 101, 112, 201
STYLE_SIZE_FRACTIONAL, MARGIN_WIDTH, GET_ZOOM = 2062, 2243, 2374
CB_FINDSTRINGEXACT, CB_SETCURSEL, CB_GETCURSEL = 0x158, 0x14E, 0x147
POINT_X_FROM_POSITION = 2164
FAMILY, SIZE = 0x470, 0x472  # standard Win32 Font dialog combo boxes


def require(condition, text):
    if not condition:
        raise RuntimeError(text)


def read_preference():
    import winreg

    path = r'Software\ru_notepad\RecentTests' + '\\' + os.environ['RU_NOTEPAD_RECENT_TEST_KEY']
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, path) as key:
        return winreg.QueryValueEx(key, 'EditorFontV1')


def choose(api, process, hwnd, *, apply, family='Arial', size='24', expected=None):
    u = api.user
    u.GetWindow.argtypes = [wintypes.HWND, wintypes.UINT]
    u.GetWindow.restype = wintypes.HWND
    u.IsWindowEnabled.argtypes = [wintypes.HWND]
    u.IsWindowEnabled.restype = wintypes.BOOL
    _post_command(api, hwnd, CHOOSE)
    found = []

    def visible():
        dialogs = [handle for handle, kind, shown in api.windows(process.pid)
                   if kind == '#32770' and shown]
        require(len(dialogs) <= 1, 'Expected one font dialog')
        if not dialogs:
            return False
        dialog = dialogs[0]
        require(u.GetWindow(dialog, 4) == hwnd, 'Unexpected modal owner')
        api.verify_owned_handles(process.pid, hwnd, dialog)
        found.append(dialog)
        return True

    _wait(api, process, visible, 'Owned native font dialog did not open', dialogs=True)
    dialog = found[0]
    choices = ((FAMILY, family), (SIZE, size)) if expected is None else ((FAMILY, expected),)
    for identifier, value in choices:
        combo = api.control(dialog, identifier)
        api.verify_owned_handles(process.pid, hwnd, dialog, combo)
        data = ctypes.create_unicode_buffer(value)
        index = api.scalar(combo, CB_FINDSTRINGEXACT, ctypes.c_size_t(-1).value,
                           ctypes.addressof(data))
        require(index < 4096, 'Known installed face or point size absent from the font dialog')
        if expected is not None:
            require(api.scalar(combo, CB_GETCURSEL) == index,
                    'Untouched restart dialog did not select ' + expected)
            continue
        require(api.scalar(combo, CB_SETCURSEL, index) == index, 'Combobox choice failed')
        api.scalar(dialog, 0x111, identifier | (1 << 16), combo)  # CBN_SELCHANGE
    button = api.control(dialog, 1 if apply else 2)
    api.verify_owned_handles(process.pid, hwnd, dialog, button)
    require(u.PostMessageW(button, 0xF5, 0, 0), 'Could not click owned font dialog button')
    _wait(api, process, lambda: not u.IsWindowVisible(dialog), 'Font dialog did not close', dialogs=True)
    _wait(api, process, lambda: bool(u.IsWindowEnabled(hwnd)), 'Font dialog did not release its owner')


def selected_size(api, hwnd):
    return api.scalar(api.editor(hwnd), STYLE_SIZE_FRACTIONAL, 32)


def verify(runtime, evidence):
    import winreg

    api = ci.Windows()
    runtime, evidence = runtime.resolve(strict=True), evidence.resolve()
    evidence.mkdir(parents=True, exist_ok=True)
    hashes = {name: ci.sha(runtime / name) for name in ci.portable.RUNTIME_NAMES}
    records = []
    with isolated_settings(), tempfile.TemporaryDirectory(prefix='ru-editor-font-') as d:
        root = Path(d)
        first, second = root / 'first', root / 'restart'
        _copy_runtime(runtime, first, hashes)
        _copy_runtime(runtime, second, hashes)

        def phase_one(process, hwnd):
            require(selected_size(api, hwnd) == 1100, 'Default point size differs')
            u = api.user
            u.GetMenu.argtypes = [wintypes.HWND]; u.GetMenu.restype = wintypes.HMENU
            u.GetSubMenu.argtypes = [wintypes.HMENU, ctypes.c_int]; u.GetSubMenu.restype = wintypes.HMENU
            u.GetMenuItemCount.argtypes = [wintypes.HMENU]; u.GetMenuItemCount.restype = ctypes.c_int
            u.GetMenuItemID.argtypes = [wintypes.HMENU, ctypes.c_int]; u.GetMenuItemID.restype = ctypes.c_uint
            settings = u.GetSubMenu(u.GetMenu(hwnd), 6)
            configurator = u.GetSubMenu(settings, u.GetMenuItemCount(settings) - 1)
            require(configurator and u.GetMenuItemCount(configurator) == 2 and
                    [u.GetMenuItemID(configurator, i) for i in range(2)] == [CHOOSE, RESET],
                    'Settings does not expose both Style configurator actions')
            h = api.editor(hwnd)
            margin = api.scalar(h, MARGIN_WIDTH, 0)
            api.command(hwnd, NEW)
            other = api.editor(hwnd)
            require(h != other, 'New tab did not create an independent editor')
            api.scalar(other, 2078)  # bind this fixture's typing to one undo step
            try:
                for c in 'undoable':
                    api.scalar(other, 0x102, ord(c), 1)
            finally:
                api.scalar(other, 2079)
            api.scalar(other, 2160, 1, 3)
            state = [api.scalar(other, n) for n in (2008, 2009, 2159, 2174, GET_ZOOM)]
            choose(api, process, hwnd, apply=False)
            require(selected_size(api, hwnd) == 1100, 'Cancel changed the point size')
            try:
                read_preference()
            except FileNotFoundError:
                pass
            else:
                raise RuntimeError('Cancel unexpectedly persisted a font preference')
            choose(api, process, hwnd, apply=True)
            ci.wait_gui(api, process, lambda: selected_size(api, hwnd) == 2400,
                        'Confirmed dialog choice did not update the active tab')
            require(read_preference() == ('v1:240:Arial', winreg.REG_SZ), 'Registry font record differs')
            require(api.editor_bytes(hwnd) == b'undoable', 'Font changed editor bytes')
            require([api.scalar(other, n) for n in (2008, 2009, 2159, 2174, GET_ZOOM)] == state,
                    'Font changed selection, dirty, undo or zoom state')
            require(api.scalar(other, MARGIN_WIDTH, 0) > margin, 'Larger line-number font clipped')
            # Use the real Undo command before normal exit, not a save/discard prompt.
            api.command(hwnd, UNDO)
            require(api.editor_bytes(hwnd) == b'', 'Undo history lost its previous edit')
            api.command(hwnd, NEXT_TAB)
            require(api.editor(hwnd) == h and selected_size(api, hwnd) == 2400, 'Inactive tab did not inherit the change')
            api.command(hwnd, NEW)
            require(selected_size(api, hwnd) == 2400, 'New tab did not inherit the change')
            for mode in (702, 704, 705, 701):  # C++, Ru, Markdown, plain; real menus
                api.command(hwnd, mode)
                editor = api.editor(hwnd)
                require(all(api.scalar(editor, STYLE_SIZE_FRACTIONAL, style) == 2400
                            for style in (0, 32, 33, 200)),
                        'Changing syntax cleared an inherited editor font size')
            editor = api.editor(hwnd)
            prior_zoom = api.scalar(editor, GET_ZOOM)
            api.command(hwnd, 502)
            require(api.scalar(editor, GET_ZOOM) == prior_zoom + 1 and
                    selected_size(api, hwnd) == 2400,
                    'Per-tab zoom altered the base point size')
            return {'cancelled_unchanged': True, 'updated_all_tabs': True, 'editor_state_and_undo': True,
                    'syntax_and_zoom_independent': True}

        def phase_two(process, hwnd):
            require(selected_size(api, hwnd) == 2400, 'Restart lost point size')
            api.command(hwnd, RESET)
            require(selected_size(api, hwnd) == 1100 and read_preference() ==
                    ('v1:110:Consolas', winreg.REG_SZ), 'Reset did not persist the default')
            return {'restart_retained': True, 'reset_persisted': True}

        for directory, tag, exercise in ((first, 'apply', phase_one), (second, 'restart', phase_two)):
            row = ci.run_gui(api, directory, evidence, name='main-gui-editor-font-' + tag,
                             arguments=('--multi-instance',), exercise=exercise, log_prefix='font-' + tag)
            records.append(row)
            ci.save_json(evidence / 'editor-font-result.json', {'phases': records, 'runtime_sha256': hashes})
            require(row.get('passed') is True, 'Font GUI phase failed: ' + row.get('error', tag))



def verify_family(runtime, evidence):
    """Prove a different face at the same size survives a real process restart."""
    import winreg

    api = ci.Windows()
    runtime, evidence = runtime.resolve(strict=True), evidence.resolve()
    evidence.mkdir(parents=True, exist_ok=True)
    hashes = {name: ci.sha(runtime / name) for name in ci.portable.RUNTIME_NAMES}
    records = []
    measurements = {}
    with isolated_settings(), tempfile.TemporaryDirectory(prefix='ru-font-family-') as d:
        root = Path(d)
        source = root / 'font-family.txt'
        count = 12
        wide_start = count + 1
        data = (('i' * count) + ' ' + ('W' * count) +
                ' end\r\niW 变量（全角） → √ ─ │\r\n').encode('utf-8')
        source.write_bytes(data)

        def open_fixture(process, hwnd):
            api.drop(api.editor(hwnd), [source])
            ci.wait_gui(api, process, lambda: (
                api.text(hwnd) == source.name + ' · ru_notepad' and
                api.scalar(api.editor(hwnd), 2006) == len(data) and
                api.editor_bytes(hwnd) == data), 'Font family fixture did not open byte-exact')

        def widths(hwnd):
            editor = api.editor(hwnd)
            require(selected_size(api, hwnd) == 1100, 'Family comparison requires 11 pt')
            require(api.scalar(editor, GET_ZOOM) == 0, 'Family comparison requires zero zoom')
            require(api.editor_bytes(hwnd) == data, 'Font family test changed editor bytes')
            # Scalar positions only; no process-local string buffer crosses processes.
            x = [api.scalar(editor, POINT_X_FROM_POSITION, 0, p)
                 for p in (0, count, wide_start, wide_start + count)]
            require(0 <= x[0] < x[1] < x[2] < x[3] < 4096,
                    'Invalid editor positions in the unwrapped font fixture')
            return [x[1] - x[0], x[3] - x[2]]

        def apply(process, hwnd):
            open_fixture(process, hwnd)
            measurements['default_widths_px'] = default = widths(hwnd)
            require(default[0] == default[1], 'Expected a measurable monospace baseline')
            choose(api, process, hwnd, apply=True, family='Arial', size='11')
            def saved_choice():
                try:
                    record = read_preference()
                except FileNotFoundError:
                    return False
                measurements['persisted_after_apply'] = record[0]
                return record == ('v1:110:Arial', winreg.REG_SZ)

            # The dialog can re-enable its owner before the command callback
            # returns and stores the choice. Wait for the product outcome.
            ci.wait_gui(api, process, saved_choice,
                        'Arial at unchanged size was not persisted')
            measurements['applied_widths_px'] = applied = widths(hwnd)
            require(applied[1] > applied[0], 'Applying Arial did not produce proportional widths')
            return {'applied_family': 'Arial', 'point_size': 11}

        def restart(process, hwnd):
            open_fixture(process, hwnd)
            measurements['restart_widths_px'] = reloaded = widths(hwnd)
            require(reloaded == measurements['applied_widths_px'],
                    'Restart did not retain Arial geometry at 11 pt')
            choose(api, process, hwnd, apply=False, expected='Arial')
            require(read_preference() == ('v1:110:Arial', winreg.REG_SZ),
                    'Inspecting and cancelling the restart dialog changed preferences')
            return {'restart_preselected_family': 'Arial', 'point_size': 11,
                    'mixed_fixture_bytes_unchanged': True}

        for tag, exercise in (('apply', apply), ('restart', restart)):
            directory = root / tag
            _copy_runtime(runtime, directory, hashes)
            row = ci.run_gui(api, directory, evidence, name='editor-font-family-' + tag,
                             arguments=('--multi-instance',), exercise=exercise,
                             log_prefix='font-family-' + tag)
            records.append(row)
            ci.save_json(evidence / 'editor-font-family-result.json',
                         {'phases': records, 'runtime_sha256': hashes, **measurements})
            require(row.get('passed') is True, 'Font-family GUI phase failed: ' + row.get('error', tag))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--runtime', type=Path, required=True)
    parser.add_argument('--evidence', type=Path, required=True)
    parser.add_argument('--family-restart-only', action='store_true')
    options = parser.parse_args()
    if not options.family_restart_only:
        verify(options.runtime, options.evidence)
    verify_family(options.runtime, options.evidence)
