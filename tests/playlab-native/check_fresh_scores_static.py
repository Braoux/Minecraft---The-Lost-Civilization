#!/usr/bin/env python3
"""Read-only static check; does not execute Minecraft, Java, or runner."""
import ast,re,sys
from pathlib import Path
assert len(sys.argv)==2
root=Path(sys.argv[1]).resolve(strict=True)
folder=root/"tests"/"playlab-native"
j=(folder/"PlaylabNativeProof.java").read_text()
ast.parse((folder/"run.py").read_text())
dp=root/"lab"/"playable"/"datapack"/"data"/"tlc_playlab"/"function"
helper=j[j.index('private Map<String,Integer> freshScores'):j.index('private boolean block')]
assert helper.index('.set(IMPOSSIBLE)')<helper.index('command(layout?')<helper.index('must(value!=IMPOSSIBLE)')
assert j.count('freshScores(true)')==1 and j.count('freshScores(false)')==1
for symbol,fn in [('LAYOUT_SCORES','smoke_layout'),('RPM_SCORES','smoke')]:
 expected=set(re.findall(r'"([a-z_]+)"',re.search(symbol+r'=List.of\((.*?)\);',j).group(1)))
 written=set(re.findall(r'scoreboard players set #([a-z_]+) tlc_lab 0',(dp/(fn+'.mcfunction')).read_text()))
 assert expected==written
 print(symbol,len(expected),'STATIC_OK')
print('RUNNER_AST_OK')
