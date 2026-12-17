"""Check the version next to the title of the Options > AddOns > Kodo Times panel (0.16.4).

The title reads the TOC's ## Version through C_AddOns.GetAddOnMetadata, else the old global GetAddOnMetadata, and
falls back to plain "Kodo Times" when neither gives a non-empty string; the panel's name (the category in the AddOns
list) stays "Kodo Times" in every case.
Runs the addon in Lua 5.1 with the stub WoW API of tools/check_volume.py; the metadata APIs are stubbed here only.
Needs the lupa package (an embedded Lua 5.1):  uv run --with lupa python tools/check_options_version.py
"""
from pathlib import Path
import ast
import re
import sys

try:
    from lupa import lua51
except ImportError:
    sys.exit('FAIL: needs lupa (Lua 5.1 for Python). Run: uv run --with lupa python tools/check_options_version.py')

root = Path(__file__).resolve().parents[1]
FILES = ['Theme.lua', 'Lines.lua', 'Pals.lua', 'Map.lua', 'Options.lua']
VERSION_RE = re.compile(r'^## Version:\s*(\S+)', re.MULTILINE)   # as in tools/check_version.py
VERSION = VERSION_RE.search((root / 'KodoTimes' / 'KodoTimes.toc').read_text(encoding='utf-8')).group(1)

# the stub WoW API is shared with check_volume.py (importing it would run its checks)
STUBS = next(node.value.value for node in ast.parse((root / 'tools' / 'check_volume.py').read_text(encoding='utf-8')).body
             if isinstance(node, ast.Assign) and getattr(node.targets[0], 'id', None) == 'STUBS')

# the options panel's FontStrings keep their text (the shared stub's FontString drops it); metadata calls are logged
EXTRA = r'''
optionsFS, metaCalls = {}, {}
local BaseCreateFrame = CreateFrame
function CreateFrame(kind, name, parent, ...)
    local f = BaseCreateFrame(kind, name, parent, ...)
    if name == "KodoTimesOptions" then
        f.CreateFontString = function()
            local fs = setmetatable({}, { __index = function(_, key) if key:match("^Get") then return function() return 1 end end return function() end end })
            function fs:SetText(s) self.text = s end
            optionsFS[#optionsFS + 1] = fs
            return fs
        end
    end
    return f
end
-- a metadata function: "ok" gives the TOC version, "error" throws, anything else is returned as it is
function Meta(api, mode, value)
    return function(addon, field)
        metaCalls[#metaCalls + 1] = { api = api, addon = addon, field = field }
        if mode == "ok" then return field == "Version" and addon == "KodoTimes" and value or nil end
        if mode == "error" then error("no metadata") end
        return value
    end
end
'''

failures = []


def check(cond, what):
    if not cond:
        failures.append(what)


def load(setup):
    """A new client with the metadata APIs that setup (Lua source) defines; Options.lua loaded. -> (globals, error)"""
    lua = lua51.LuaRuntime(unpack_returned_tuples=True)
    lua.execute(STUBS)
    lua.execute(EXTRA)
    g = lua.globals()
    g.TOC_VERSION = VERSION
    lua.execute(setup)
    try:
        for name in FILES:
            g.LoadAddonFile((root / 'KodoTimes' / name).read_text(encoding='utf-8'), name)
        g.FireEvent('ADDON_LOADED', 'KodoTimes')
    except Exception as e:   # a load error is a failure of the case, reported below
        return g, e
    return g, None


def title(g):
    texts = [fs.text for fs in g.optionsFS.values()]
    return texts[0] if texts else None


def plain(s):
    """The text without WoW colour codes."""
    return re.sub(r'\|c[0-9a-fA-F]{8}|\|r', '', s or '')


def calls(g):
    return [(c.api, c.addon, c.field) for c in g.metaCalls.values()]


def panel_name(g):
    panel = g.KodoTimesOptions
    return panel.name if panel is not None else None


check(re.fullmatch(r'\d+(?:\.\d+)+', VERSION or '') is not None, f'KodoTimes.toc ## Version is not dotted numbers: {VERSION!r}')

# the number lives only in the TOC: Options.lua has no version written into it
options_src = (root / 'KodoTimes' / 'Options.lua').read_text(encoding='utf-8')
code = '\n'.join(line.split('--', 1)[0] for line in options_src.splitlines())   # comments may name the release
check(VERSION not in code, f'Options.lua code contains the version {VERSION} itself')
check('GetAddOnMetadata' in code, 'Options.lua does not read the metadata')

# (a) C_AddOns.GetAddOnMetadata gives the TOC version (the old global is there too, but is not needed)
CASES_VERSION = [
    ('C_AddOns.GetAddOnMetadata', 'C_AddOns = { GetAddOnMetadata = Meta("C_AddOns", "ok", TOC_VERSION) }', ['C_AddOns']),
    ('C_AddOns first, the global unused',
     'C_AddOns = { GetAddOnMetadata = Meta("C_AddOns", "ok", TOC_VERSION) }\n'
     'GetAddOnMetadata = Meta("global", "ok", "9.9.9")', ['C_AddOns']),
    # (b) only the old global GetAddOnMetadata
    ('only the global GetAddOnMetadata', 'GetAddOnMetadata = Meta("global", "ok", TOC_VERSION)', ['global']),
    ('C_AddOns without GetAddOnMetadata, the global',
     'C_AddOns = {}\nGetAddOnMetadata = Meta("global", "ok", TOC_VERSION)', ['global']),
    ('C_AddOns throws, the global',
     'C_AddOns = { GetAddOnMetadata = Meta("C_AddOns", "error") }\n'
     'GetAddOnMetadata = Meta("global", "ok", TOC_VERSION)', ['C_AddOns', 'global']),
]
for what, setup, apis in CASES_VERSION:
    g, err = load(setup)
    check(err is None, f'{what}: Options.lua failed to load: {err}')
    t = title(g)
    check(plain(t) == f'Kodo Times {VERSION}', f'{what}: title {t!r}, expected "Kodo Times {VERSION}"')
    check(t is not None and t.startswith('Kodo Times |c') and t.endswith(f'{VERSION}|r'),
          f'{what}: title {t!r} does not dim only the version')
    check(calls(g) == [(api, 'KodoTimes', 'Version') for api in apis], f'{what}: metadata calls {calls(g)}')
    check(panel_name(g) == 'Kodo Times', f'{what}: panel name {panel_name(g)!r}')

# (c) no API, an API that throws or gives no usable string: plain "Kodo Times", and Options.lua loads
CASES_PLAIN = [
    ('no metadata API', ''),
    ('C_AddOns is not a table', 'C_AddOns = true'),
    ('C_AddOns throws', 'C_AddOns = { GetAddOnMetadata = Meta("C_AddOns", "error") }'),
    ('the global throws', 'GetAddOnMetadata = Meta("global", "error")'),
    ('both throw', 'C_AddOns = { GetAddOnMetadata = Meta("C_AddOns", "error") }\nGetAddOnMetadata = Meta("global", "error")'),
    ('C_AddOns gives an empty string', 'C_AddOns = { GetAddOnMetadata = Meta("C_AddOns", "value", "") }'),
    ('the global gives an empty string', 'GetAddOnMetadata = Meta("global", "value", "")'),
    ('both give nil', 'C_AddOns = { GetAddOnMetadata = Meta("C_AddOns", "value", nil) }\n'
                      'GetAddOnMetadata = Meta("global", "value", nil)'),
    ('the global gives a number', 'GetAddOnMetadata = Meta("global", "value", 16)'),
]
for what, setup in CASES_PLAIN:
    g, err = load(setup)
    check(err is None, f'{what}: Options.lua failed to load: {err}')
    check(title(g) == 'Kodo Times', f'{what}: title {title(g)!r}, expected exactly "Kodo Times"')
    check(panel_name(g) == 'Kodo Times', f'{what}: panel name {panel_name(g)!r}')
    helper = g.NS.AddonVersion
    check(helper is not None and helper() is None, f'{what}: ns.AddonVersion is missing or gave {helper and helper()!r}')

if failures:
    print('FAIL:')
    for failure in failures:
        print('  ' + failure)
    sys.exit(1)
print(f'PASS: the options panel title shows the TOC version ({VERSION}) from C_AddOns or the old global, plain '
      f'"Kodo Times" without one; the panel name stays "Kodo Times"')
