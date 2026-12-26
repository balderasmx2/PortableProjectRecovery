"""Host-side helpers. Their source is static. Read project.json beside the script."""
FUSION = """# Launch from the Fusion Scripts menu in an empty composition.
import json
from pathlib import Path
data=json.loads(Path(__file__).with_name('project.json').read_text(encoding='utf-8'))
comp=globals().get('comp') or fusion.GetCurrentComp()
offset=int(comp.GetAttrs()['COMPN_GlobalStart'])
comp.StartUndo('Import recovered text tracks')
try:
    for g in data['graphics']:
        title=comp.AddTool('TextPlus',-32768,-32768)
        title.SetAttrs({'TOOLS_Name':'Recovered_'+g['id']})
        title.StyledText=g['value']
        title.Size=g['boxes'][0][3]/540.0
        title.Center=comp.Path()
        for i,(x,y,w,h) in enumerate(g['boxes']):
            title.Center[offset+g['start']+i]={1:(x+w/2)/960,2:1-(y+h/2)/540}
        title.SetAttrs({'TOOLNT_GlobalIn':offset+g['start'],'TOOLNT_GlobalOut':offset+g['end']-1})
finally:
    comp.EndUndo(True)
"""
HOUDINI = """# Execute inside Houdini from this file. Imports 2D reference tracks only.
import json,hou
from pathlib import Path
data=json.loads(Path(__file__).with_name('project.json').read_text(encoding='utf-8'))
with hou.undos.group('Recovery 2D graphics tracks'):
    for g in data['graphics']:
        node=hou.node('/obj').createNode('null','Recovery_'+g['id'])
        node.setComment('Normalized title center. Frame 1 equals master F0. No depth estimate.')
        for i,(x,y,w,h) in enumerate(g['boxes']):
            for name,value in [('tx',(x+w/2)/960),('ty',1-(y+h/2)/540)]:
                key=hou.Keyframe()
                key.setFrame(1+g['start']+i)
                key.setValue(value)
                node.parm(name).setKeyframe(key)
        node.moveToGoodPosition()
"""
