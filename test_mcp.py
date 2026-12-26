import asyncio
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
import recovery_mcp as api


async def scan():
    """Real transport smoke test. Leave inspection and decision to the editor's agent."""
    config = StdioServerParameters(command=str(Path(__file__).resolve().with_name('recovery-mcp')))
    async with stdio_client(config) as (reader, writer), ClientSession(reader, writer) as client:
        info = await client.initialize()
        print(info.protocolVersion, [t.name for t in (await client.list_tools()).tools])
        async def call(name, **args):
            response = await client.call_tool(name, args)
            if response.isError:
                raise RuntimeError(response.content[0].text)
            return json.loads(response.content[0].text)
        assert sorted(t.name for t in (await client.list_tools()).tools) == ["advise_edit", "ai_stems", "editable_timeline", "review_packet", "studio_case"]
        result = await call("review_packet")
        print(result["case_id"], result["coverage"], result["recorded"])


class RecoveryTools(unittest.TestCase):
    def test_packet(self):
        from fixture import build
        with tempfile.TemporaryDirectory() as folder, patch.object(api.r, 'RUN', Path(folder)):
            api.stage(build(Path(folder))[0])
            packet = api.review_packet()
            self.assertEqual(packet['coverage'], {'returned': 3, 'total': 3})
            self.assertIsNone(packet['next_offset'])
            self.assertEqual(packet['rows_returned'], 3)
            self.assertEqual(packet['boundary_count'], 2)
            self.assertEqual(packet['measured_boundary_ids'], [b['event_id'] for b in packet['boundaries']])
            self.assertIn(packet['case_id'], packet['guidance'])
            with self.assertRaisesRegex(ValueError, 'review_packet'):
                api.advise_edit('AQUA', 'Check E002 before conforming.')
            self.assertFalse(api.recovery_status()['recorded'])
            self.assertEqual(sorted(x['event_id'] for x in packet['boundaries']), ['E002','E003'])
            self.assertFalse(packet['recorded'])
            self.assertTrue(api.review_packet()['reused'])
            api.advise_edit(packet['case_id'], 'Check E002 F35 and F36 by eye before conform.')
            self.assertTrue(api.review_packet()['recorded'])

    def test_scoped_review(self):
        from fixture import build
        with tempfile.TemporaryDirectory() as folder, patch.object(api.r, 'RUN', Path(folder)):
            movie = build(Path(folder))[0]
            sha = api.stage(movie)
            with self.assertRaises(ValueError):
                api.recover_edit('wrong')
            result = api.recover_edit(sha)
            key = result['case_id']
            self.assertFalse(result['reused'])
            self.assertTrue(api.recover_edit(sha)['reused'])
            with self.assertRaises(ValueError):
                api.inspect_cuts('../')
            reason = 'Check E002 F35 to F36 by eye before conform.'
            with self.assertRaises(ValueError):
                api.advise_edit(key, reason)
            self.assertEqual(api.inspect_cuts(key)['coverage']['returned'], 3)
            with self.assertRaises(ValueError):
                api.advise_edit(key, reason+' E999')
            self.assertEqual([f['frame'] for f in api.check_boundary(key, 'E002')['frames']], list(range(34,39)))
            with self.assertRaises(ValueError):
                api.check_boundary(key, 'E001')
            self.assertFalse(api.advise_edit(key, reason)['clearance'])
            self.assertEqual(api.advise_edit(key, reason+' again')['reason'], reason)
            self.assertTrue(api.recovery_status()['recorded'])
            api.stage(movie)
            with self.assertRaises(ValueError):
                api.inspect_cuts(key)
            movie.write_bytes(b'fixture changed')
            with self.assertRaises(ValueError):
                api.recover_edit(sha)


if __name__ == '__main__':
    asyncio.run(scan())
