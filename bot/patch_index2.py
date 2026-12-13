# -*- coding: utf-8 -*-
"""One-off patch of make_index.py: list the method / lessons document in the index."""
p = 'make_index.py'
s = open(p, encoding='utf-8').read()
a = "    L.append('- `milestones.log`：节点流水（一行一个）')\n"
b = a + "    L.append('- `打法与心得.md`：到达 10000 的打法、依据的规则和经验总结')\n"
assert s.count(a) == 1
s = s.replace(a, b)
open(p, 'w', encoding='utf-8').write(s)
import ast
ast.parse(s)
print('patched')
