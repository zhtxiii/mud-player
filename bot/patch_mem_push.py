# -*- coding: utf-8 -*-
"""One-off memory update (2026-11-28): record the GitHub push of the local fixes."""
import io

P = r'C:\Users\Administrator\.zcode\cli\memories\projects\mud-de50e59945a596ef\memory\mud-local-run-setup.md'
s = io.open(P, encoding='utf-8', errors='replace').read()
old = '- Repo: `C:' + chr(92) + 'Users' + chr(92) + 'project' + chr(92) + 'mud' + chr(92) + 'MUD-ES2` (commit `de4f3bb`).'
assert old in s, 'anchor missing'
new = ('- Repo: `C:' + chr(92) + 'Users' + chr(92) + 'project' + chr(92) + 'mud' + chr(92) + 'MUD-ES2` (clone of '
       'https://github.com/zhtxiii/MUD-ES2, branch main; origin HEAD was de4f3bb until 2026-11-28). '
       'The working tree stays UNCOMMITTED (the live game runs off it); all local fixes were pushed to GitHub on '
       '2026-11-28 as 4 commits by zhtxiii (77f8650 guildhall, 533ab3c tell_room, e748e84 score, 9271cfd compile-warning '
       'cleanup, 98 files) from a clean sparse clone at `C:' + chr(92) + 'Users' + chr(92) + 'project' + chr(92) + 'mud' + chr(92) +
       'MUD-ES2-push` (clone --no-checkout + sparse-checkout patterns excluding the two Windows-invalid paths '
       '`torn_pink_cloth.` and `stone' + chr(92) + 'b' * 5 + 'stoneroom.c`, then copy the modified files over; committing in the '
       'original clone segfaults or commits bogus deletions because of those paths). gh has two accounts: yinhe2015 and '
       'zhtxiii (active; `gh auth switch -u zhtxiii`; `gh auth setup-git` wires the credential helper). git for Windows '
       'refuses the invalid paths unless `-c core.protectNTFS=false`.')
s = s.replace(old, new, 1)
io.open(P, 'w', encoding='utf-8', errors='replace').write(s)
print('memory updated')
