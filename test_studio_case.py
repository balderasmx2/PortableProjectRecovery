import asyncio,json,tempfile,unittest,sys
from pathlib import Path
from unittest.mock import patch
from mcp import ClientSession,StdioServerParameters
from mcp.client.stdio import stdio_client
import recovery as r,studio_case as api

class Console(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup)
        switch=patch.object(r,'RUN',Path(temp.name));switch.start();self.addCleanup(switch.stop)
    def case(self,*args):
        d=r.new()
        r.process(d,design=args)
        api.pin(d.name)
        return d
    def test_scope_and_text(self):
        a=self.case('book',None)
        b=api.invoke('brief')
        self.assertEqual(b['kind'],'book')
        self.assertIn('First light',api.invoke('text',a.name,['P002'])['text'])
        with self.assertRaises(ValueError):api.invoke('text',a.name,['../../private'])
        with self.assertRaises(ValueError):api.invoke('advise',a.name,reason='Check P002 before any edit.')
        c=self.case('print',None,'es_MX','')
        with self.assertRaises(ValueError):api.invoke('inspect',a.name,['P001'])
        rows=api.invoke('inspect',c.name,['P001','P002'])['evidence']
        self.assertTrue(rows[0]['copy_findings'])
        self.assertFalse((a/'review.json').exists())
    def test_art(self):
        d=self.case(None,{'from':'$999','to':'$799'})
        target=api.invoke('brief')['brief']['eligible']
        self.assertTrue(target)
        with self.assertRaises(ValueError):api.invoke('proof',d.name,[target])
        api.invoke('inspect',d.name,[target])
        self.assertEqual(api.invoke('proof',d.name,[target])['proof']['outside_changed'],0)
        with self.assertRaises(ValueError):api.invoke('proof',d.name,['T888'])
    def test_stdio(self):
        d=self.case('catalog',None)
        async def exercise():
            cfg=StdioServerParameters(command=sys.executable,args=['-B','-c',"import recovery_mcp as a;a.r.RUN=a.Path("+repr(str(r.RUN))+");a.server.run(transport='stdio')"],cwd=str(r.ROOT))
            async with stdio_client(cfg) as pair,ClientSession(*pair) as client:
                await client.initialize()
                self.assertIn('studio_case',[x.name for x in (await client.list_tools()).tools])
                async def call(action,**args):
                    res=await client.call_tool('studio_case',dict(action=action,case_id=d.name,**args))
                    self.assertFalse(res.isError,res.content[0].text)
                    return json.loads(res.content[0].text)
                packet=await call('brief')
                self.assertEqual(len(packet['ids']),4)
                self.assertNotIn(str(r.RUN),json.dumps(packet))
                evidence=(await call('inspect',ids=packet['ids']))['evidence']
                self.assertEqual(evidence[1]['products'],[['NF-120','$49.00']])
                self.assertEqual(evidence[3]['products'],[['NF-120','$59.00']])
                self.assertTrue(evidence[1]['assets'])
                text='Fixture check P002 and P004 for conflicting price.'
                result=await call('advise',reason=text)
                self.assertFalse(result['clearance'])
                self.assertTrue((await call('advise',reason='Never overwrite the first review.'))['already_recorded'])
                self.assertEqual(r.load(d/'review.json')['reason'],text)
        asyncio.run(exercise())
