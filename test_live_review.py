import tempfile, unittest, json
from pathlib import Path
from live_review import snapshot

class LiveReview(unittest.TestCase):
    def test_follows_selection_and_review(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            self.assertTrue(snapshot(root)['waiting'])
            key='rc-0123456789'
            folder=root/key
            folder.mkdir()
            state=root/'.mcp-stage.json'
            state.write_text(json.dumps(dict(case=key,sha='a')))
            (folder/'project.json').write_text(json.dumps(dict(mode='split',items={'M':dict(sha='a',path='private',name='test.mov')},cuts=[],fps=24,frames_checked=48)))
            (folder/'events.jsonl').write_text('{"action":"check_boundary","event_id":"E002","frames":[]}\n{')
            value=snapshot(root)
            self.assertNotIn('private',str(value))
            self.assertIsNone(value['note'])
            self.assertIn('E002',value['checks'])
            (folder/'review.json').write_text('{"reason":"Check the tail"}')
            self.assertEqual(snapshot(root)['note'],'Check the tail')
            state.write_text(json.dumps(dict(case=key,sha='b')))
            with self.assertRaises(ValueError):snapshot(root)


class Findings(unittest.TestCase):
    def test_links(self):
        from live_review import findings
        cuts=[dict(id='E001',start=0,end=4),dict(id='E002',start=4,end=9),dict(id='E003',start=9,end=10)]
        checks={'E003':[dict(frame=9,percent_at_or_below_10=100)]}
        self.assertFalse(findings(None,cuts,checks))
        self.assertEqual(list(findings('Check E003 and E002.',cuts,checks)),['E003'])
        rows=findings('E003 | Black tail | Check F9\nE002 | Exposure | Compare F4\nE999 | Bad | Reject',cuts,checks)
        self.assertEqual(list(rows),['E003','E002'])
        self.assertTrue(rows['E002']['direct'])
        self.assertEqual(rows['E003']['cue'],'Check F9')

    def test_priority_is_not_rgb_rank(self):
        from live_review import findings
        cuts=[dict(id='E001'),dict(id='E002',start=3,end=7,change=32),dict(id='E003',start=7,end=9,change=55)]
        rows=findings('E002 | Highest incoming change | Highest in master. Check F3.\nE003 | Tail | Verify ending.',cuts,{})
        self.assertEqual(list(rows),['E002','E003'])
        self.assertEqual(rows['E002']['label'],'RGB #2 · 32.00')
        self.assertEqual(rows['E002']['cue'],'Check F3.')
