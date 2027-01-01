#!/usr/bin/env python3
"""Experimental source-only compile isolation, checked against baseline."""
from pathlib import Path
import re

files = (
    'miner.cpp', 'validation.cpp', 'coins.cpp', 'core_write.cpp',
    'consensus/tx_verify.cpp', 'assets/assets.cpp', 'assets/messages.cpp',
    'assets/rewards.cpp', 'rpc/assets.cpp', 'rpc/messages.cpp', 'rpc/rewards.cpp',
)

def replace_once(s, old, new):
    assert s.count(old) == 1, repr(old)
    return s.replace(old, new)

for name in files:
    path = Path('src') / name
    s = path.read_text()
    # Existing wallet-only include dependencies must not require BDB for a
    # --disable-wallet configuration. All enabled-wallet includes stay intact.
    s, count = re.subn(
        r'(?m)^#include [<"]wallet/[^\n]+(?:\n#include [<"]wallet/[^\n]+)*\n',
        lambda m: '#ifdef ENABLE_WALLET\n' + m.group(0) + '#endif\n',
        s,
    )
    assert count > 0, name
    # Make ENABLE_WALLET visible before evaluating any guarded include.
    first_include = re.search(r'(?m)^#include ', s).start()
    s = s[:first_include] + '#if defined(HAVE_CONFIG_H)\n#include "config/raven-config.h"\n#endif\n\n' + s[first_include:]
    if name == 'core_write.cpp':
        s = replace_once(s, '#include <iomanip>\n', '#include <iomanip>\n#include <cmath>\n')
    if name == 'miner.cpp':
        # Built-in CPU miner needs a wallet; block assembly and external
        # mining RPCs do not. Keep GenerateRavens callable by common code.
        s = replace_once(s, 'extern std::vector<CWalletRef> vpwallets;\n',
                         '#ifdef ENABLE_WALLET\nextern std::vector<CWalletRef> vpwallets;\n#endif\n')
        s = replace_once(s, 'static bool ProcessBlockFound(', '#ifdef ENABLE_WALLET\nstatic bool ProcessBlockFound(')
        s = replace_once(s, 'int GenerateRavens(bool fGenerate, int nThreads, const CChainParams& chainparams)\n{',
                         '#endif // ENABLE_WALLET\n\nint GenerateRavens(bool fGenerate, int nThreads, const CChainParams& chainparams)\n{\n#ifdef ENABLE_WALLET')
        s = replace_once(s, '    return(numCores);\n}', '    return(numCores);\n#else\n    return GetNumCores();\n#endif\n}')
    if name == 'rpc/assets.cpp':
        s = replace_once(s, 'void CheckRestrictedAssetTransferInputs(',
                         '#ifdef ENABLE_WALLET\nvoid CheckRestrictedAssetTransferInputs(')
        s = replace_once(s, '\nstd::string AssetActivationWarning()', '\n#endif // ENABLE_WALLET\n\nstd::string AssetActivationWarning()')
    if name == 'rpc/rewards.cpp':
        # All entries in this table are already conditional; avoid an empty
        # C++ array in the walletless build.
        s = replace_once(s, 'static const CRPCCommand commands[] =', '#ifdef ENABLE_WALLET\nstatic const CRPCCommand commands[] =')
        s = replace_once(s, 'void RegisterRewardsRPCCommands(CRPCTable &t)\n{',
                         '#endif // ENABLE_WALLET\n\nvoid RegisterRewardsRPCCommands(CRPCTable &t)\n{\n#ifdef ENABLE_WALLET')
        s = replace_once(s, '        t.appendCommand(commands[vcidx].name, &commands[vcidx]);\n}',
                         '        t.appendCommand(commands[vcidx].name, &commands[vcidx]);\n#endif\n}')
    if name == 'consensus/tx_verify.cpp':
        # These calls previously relied on transitive argument-dependent lookup.
        s, count = re.subn(r'(?<!std::)\bmake_pair\(', 'std::make_pair(', s)
        assert count == 3, count
    path.write_text(s)

# The non-wallet asset parser and consensus code share this passive data type.
# Move its definition intact to the common header that wallet.h already
# includes; no field, layout, serialization or behavior changes.
wallet = Path('src/wallet/wallet.h')
types = Path('src/assets/assettypes.h')
w = wallet.read_text()
a = types.read_text()
# CTxDestination stores CKeyID by value; complete that type before the
# variant is instantiated, independently of any wallet include order.
a = replace_once(a, '#include "script/standard.h"\n', '#include "pubkey.h"\n#include "script/standard.h"\n')
m = re.search(r'/\*\* RVN START \*/\n(struct CAssetOutputEntry\n\{.*?\n\};)\n/\*\* RVN END \*/\n', w, re.S)
assert m is not None
assert w.count(m.group(0)) == 1
w = replace_once(w, m.group(0), '')
a = replace_once(a, 'class CAssetsCache;\n', 'class CAssetsCache;\n\n' + m.group(1) + '\n')
wallet.write_text(w)
types.write_text(a)
