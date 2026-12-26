import json, tempfile, unittest
from pathlib import Path
from xml.etree import ElementTree as ET
import playback as p
from fixture import build
from split import split

class Decisions(unittest.TestCase):
    def test_edits(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            d=root/'rc-1111111111'
            d.mkdir()
            src=build(root)[0]
            s=split(src,d,lambda x:None)
            (d/'events.jsonl').touch()
            p.r.put(root/'.mcp-stage.json',dict(case=d.name,sha=s['items']['M']['sha']))
            original=(d/'timeline.xml').read_bytes()
            p.build(d)
            self.assertEqual(len(list((d/'preview').glob('*.jpg'))),s['frames_checked'])
            def edit(action,revision,**kw):
                return p.save(root,dict(key=d.name,event='E002',action=action,revision=revision,**kw))
            edit('keep',0)
            with self.assertRaises(ValueError):edit('flag',0)
            edit('flag',1)
            with self.assertRaises(ValueError):edit('trim',2,tail=25)
            edit('trim',2,head=2,tail=3)
            x=ET.fromstring(p.revised_xml(d))
            self.assertEqual([e.findtext('start') for e in x.findall('.//clipitem')],['0','36','55'])
            self.assertEqual(x.findall('.//clipitem')[1].findtext('in'),'38')
            edit('trim',3,tail=24)
            self.assertEqual(len(ET.fromstring(p.revised_xml(d)).findall('.//clipitem')),2)
            self.assertEqual(edit('reset',4)['frames'],s['frames_checked'])
            self.assertEqual((d/'timeline.xml').read_bytes(),original)
