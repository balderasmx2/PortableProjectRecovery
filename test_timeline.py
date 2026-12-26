import unittest,tempfile,asyncio
from pathlib import Path
from unittest.mock import patch
from xml.etree import ElementTree as ET
import timeline as t
import timeline_job as job

class Rebuild(unittest.TestCase):
    def setUp(self):
        self.info=dict(frames=60,width=1920,height=1080,file='Fixture.mp4',rate='30',cuts=[
            dict(start=i,end=i+30,id='E%03d'%(i//30+1),src_in=i,source='M',status='matched') for i in [0,30]])
        self.s=dict(mode='split',items={'M':dict(count=60,rate='30',sha='abc')},cuts=self.info['cuts'])
        self.a=dict(mode='audio',source_in_s=0,rate=48000,samples=96640,items={'M':dict(sha='abc')})
    def test_xml(self):
        tree=ET.fromstring(t.xml(self.info,t.ROLES,'Test'))
        self.assertEqual(len(tree.findall('.//video/track/clipitem')),2)
        pairs=tree.findall('.//audio/track/clipitem')
        self.assertEqual([e.findtext('sourcetrack/trackindex') for e in pairs],['1','2']*4)
        self.assertEqual([e.findtext('name') for e in pairs],[k+'.wav' for k in t.ROLES for _ in range(2)])
        for node in pairs:
            self.assertEqual([node.findtext(f) for f in ['start','end','in','out']],['0','60','0','60'])
    def test_coverage(self):
        self.assertEqual(t.validate(self.s,self.a),640)
        for bad in [dict(samples=95999),dict(samples=97600),dict(source_in_s=3),dict(items={'M':dict(sha='other')})]:
            with self.assertRaises(ValueError):t.validate(self.s,{**self.a,**bad})
        self.s['cuts'][1]['start']=31
        with self.assertRaises(ValueError):t.validate(self.s,self.a)
    def test_record(self):
        with tempfile.TemporaryDirectory() as tmp,patch.object(t.r,'RUN',Path(tmp)),patch.object(job,'snapshot',return_value={}):
            d=t.r.new()
            with patch.object(job,'get',return_value=d),patch.object(job,'status',return_value={'status':'ready','recorded':False}):
                with self.assertRaises(ValueError):asyncio.run(job.run('advise','rc-0000000000','Test recommendation for the timeline'))
                result=asyncio.run(job.run('advise',d.name,'Test recommendation for the timeline'))
                self.assertFalse(result['clearance'])
                self.assertTrue(result['recorded'])
                self.assertFalse((d/'review.json').exists())
    def test_aqua_tail(self):
        s=dict(frames=902,rate='30',samples=1443840,extra_samples=640,cuts=[dict(end=902)])
        q=job.timing(s)
        self.assertAlmostEqual(q['picture_end_s'],902/30)
        self.assertEqual(q['wav_only_frame_equivalent'],.4)
        self.assertEqual(q['hypothetical_30s_end']['samples_excluded_from_full_wav'],3840)
        self.assertFalse(q['content_sync_verified'])
        with self.assertRaises(ValueError):job.timing(dict(s,frames=900))
