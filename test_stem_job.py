import json, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
import stem_job as job

class StagedAudio(unittest.TestCase):
    def test_scope(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(job.r,'RUN',Path(tmp)),patch.object(job.subprocess,'Popen') as launch:
            root=job.r.RUN
            job.r.put(root/'.mcp-stage.json',dict(path='/local/master.mp4',sha='abc',case='rc-0123456789'))
            self.assertEqual(job.run('status')['status'],'staged')
            state=job.run('start')
            key=state['case_id']
            self.assertEqual(job.run('start')['case_id'],key)
            launch.assert_called_once()
            with self.assertRaises(ValueError):job.run('advise',key,'FX01 check at 0s before use.')
            d=root/key
            job.r.put(d/'project.json',dict(mode='audio',ai=True,items={'M':dict(path='/local/master.mp4',sha='abc')},cues=[dict(id='FX01',peak_s=0)]))
            job.r.put(d/'progress.json',dict(ready=True))
            with self.assertRaises(ValueError):job.run('advise',key,'FX01 check at 0s before use.')
            self.assertNotIn('/local/',json.dumps(job.run('status')))
            with self.assertRaises(ValueError):job.run('advise',key,'FX99 check at 0s before use.')
            with self.assertRaises(ValueError):job.run('advise','rc-0123456789','FX01 check at 0s before use.')
            self.assertFalse(job.run('advise',key,'FX01 check at 0s before use.')['clearance'])
            self.assertTrue(job.run('status')['recorded'])
            self.assertEqual(job.r.load(root/'.mcp-stage.json')['case'],'rc-0123456789')

    def test_default_and_tiger_only(self):
        from recovery_mcp import stage
        with tempfile.TemporaryDirectory() as tmp, patch.object(job.r,'RUN',Path(tmp)),patch.object(job.subprocess,'Popen'):
            f=Path(tmp)/'mix.wav'
            f.write_bytes(b'fixture')
            for mode in ['archive','tiger']:
                stage(f,**({} if mode=='archive' else dict(mode=mode)))
                state=job.run('start')
                d=Path(tmp)/state['case_id']
                self.assertEqual(job.r.load(d/'job.json')['mode'],mode)
                self.assertEqual(state['pipeline'],'TIGER + Kim Vocal 2' if mode=='archive' else 'TIGER only')
                job.r.put(d/'progress.json',dict(error='test ended'))
            with self.assertRaises(ValueError):stage(f,mode='unknown')

    def test_automatic_handoff(self):
        import asyncio
        import recovery_mcp as api
        with tempfile.TemporaryDirectory() as tmp, patch.object(job.r,'RUN',Path(tmp)),patch.object(job.subprocess,'Popen') as launch:
            f=Path(tmp)/'master.mp4'
            f.write_bytes(b'fixture')
            api.stage(f)
            start=asyncio.run(job.supervise('start',wait=0))
            self.assertTrue(start['continue_automatically'])
            key=start['case_id']
            d=Path(tmp)/key
            async def finish(seconds):
                job.r.put(d/'project.json',dict(mode='audio',ai=True,items={'M':job.r.load(d/'job.json')},
                    cues=[dict(id='FX06',peak_s=22.48,attack_peak_dbfs=-8.2),dict(id='FX01',peak_s=3.,attack_peak_dbfs=-3.42)]))
                job.r.put(d/'progress.json',dict(ready=True))
            with patch('stem_job.asyncio.sleep',side_effect=finish):
                ready=asyncio.run(job.supervise('status',key,wait=1))
            self.assertEqual(ready['peak_order'],['FX01','FX06'])
            note='FX01 | Attack | Listen at 3.0 seconds.'
            with self.assertRaises(ValueError):api.advise_edit(key,note)
            with self.assertRaises(ValueError):job.run('advise',key,note+' E011')
            saved=asyncio.run(job.supervise('advise',key,note))
            self.assertTrue(saved['saved_now'])
            self.assertEqual(saved['case_id'],key)
            self.assertFalse(job.run('advise',key,note)['saved_now'])
            launch.assert_called_once()
