"""Local HTTP contract tests. No provider, DNS or real customer calls."""
from __future__ import annotations

import json
import unittest
from unittest.mock import patch
from starlette.testclient import TestClient
from app import MAX_MCP_REQUEST_BYTES, app, mcp, _hosts

HEADERS = {'accept': 'application/json, text/event-stream', 'content-type': 'application/json'}
EXAMPLE_URL = 'https://service.example.org/mcp'


def decode(response):
    if response.headers.get('content-type', '').startswith('text/event-stream'):
        lines = [line[6:] for line in response.text.splitlines() if line.startswith('data: ')]
        return json.loads(lines[-1])
    return response.json()


class PublicMCPContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client_context = TestClient(app)
        cls.client = cls.client_context.__enter__()

    @classmethod
    def tearDownClass(cls):
        cls.client_context.__exit__(None, None, None)

    def rpc(self, method, params=None, headers=None):
        resp = self.client.post('/mcp', json={'jsonrpc':'2.0','id':1,'method':method,'params':params or {}}, headers={**HEADERS, **(headers or {})})
        self.assertEqual(resp.status_code, 200, resp.text)
        return decode(resp)

    def call(self, name, args):
        return self.rpc('tools/call', {'name': name, 'arguments': args})['result']

    def test_health_candidate_not_existing_version(self):
        response = self.client.get('/health')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['version'], mcp.version)
        self.assertEqual(mcp.version, '1.1.1rc1')

    def test_initialize_and_exact_readonly_tools(self):
        self.assertIn('result', self.rpc('initialize', {'protocolVersion':'2025-03-26','capabilities':{},'clientInfo':{'name':'synthetic-local','version':'1'}}))
        tools = self.rpc('tools/list')['result']['tools']
        self.assertEqual({tool['name'] for tool in tools},{'architect_system','diagnose_system','plan_mcp_workflow','build_production_manifest','verify_evidence_receipt'})
        for tool in tools:
            self.assertTrue(tool['annotations']['readOnlyHint'])
            self.assertFalse(tool['annotations']['openWorldHint'])
            self.assertFalse(tool['annotations']['destructiveHint'])
            self.assertEqual(tool['outputSchema']['type'],'object')

    def test_five_tools_structured_http_success(self):
        cases=[('architect_system',{'process_name':'Example','objective':'Check synthetic metadata'},'owner','HUMAN_OWNER'),('diagnose_system',{'process_name':'Example','observed_state':'A','expected_state':'B'},'status','GAP'),('plan_mcp_workflow',{'goal':'Example','available_tools':['report'],'write_actions_requested':True},'execution','NOT_EXECUTED'),('build_production_manifest',{'service_name':'Example','public_mcp_url':EXAMPLE_URL},'status','READY_FOR_EXTERNAL_VERIFICATION'),('verify_evidence_receipt',{'receipt_id':'SYNTHETIC','artifact_sha256':'a'*64,'quality_gate_status':'GREEN','endpoint_status':'REACHABLE','owner_approval':True},'verification_scope','DECLARED_FIELDS_ONLY')]
        for name,args,field,expected in cases:
            with self.subTest(name=name):
                result=self.call(name,args)
                self.assertFalse(result.get('isError'),result)
                self.assertEqual(result['structuredContent'][field],expected)

    def test_invalid_urls_blocked_without_reflecting_input(self):
        for value in ('https://','http://service.example.org/mcp','https://service.example.org/other','https://service.example.org:99999/mcp','https://name:synthetic@service.example.org/mcp','https://service.example.org/mcp?','https://service.example.org/mcp#fragment','https://192.168.10.2/mcp','https://service.example.org/mcp/../mcp','https://service.example.org//mcp','https://service.example.org/%6dcp','https://service.example.org/mcp\\'):
            with self.subTest(url=value):
                result=self.call('build_production_manifest',{'service_name':'Example','public_mcp_url':value})
                self.assertEqual(result['structuredContent']['status'],'BLOCKED')
                self.assertEqual(result['structuredContent']['public_mcp_url'],'[invalid declaration omitted]')

    def test_domain_and_auth_declarations(self):
        args={'service_name':'Example','public_mcp_url':EXAMPLE_URL,'external_domains':['api.example.org']}
        self.assertEqual(self.call('build_production_manifest',args)['structuredContent']['status'],'BLOCKED')
        args['auth_mode']='OAUTH'
        self.assertEqual(self.call('build_production_manifest',args)['structuredContent']['status'],'READY_FOR_EXTERNAL_VERIFICATION')
        args['external_domains']=['https://api.example.org/path']
        self.assertEqual(self.call('build_production_manifest',args)['structuredContent']['status'],'BLOCKED')

    def test_evidence_not_verified_by_count(self):
        result=self.call('diagnose_system',{'process_name':'Example','observed_state':'A','expected_state':'A','evidence':['Declared synthetic item']})
        data=result['structuredContent']
        self.assertEqual(data['status'],'MATCH')
        self.assertEqual(data['evidence_count'],1)
        self.assertTrue(data['missing_evidence'])
        result=self.call('diagnose_system',{'process_name':'Example','observed_state':'A','expected_state':'A','evidence':['   ']})
        self.assertTrue(result.get('isError'),result)

    def test_item_and_text_limits_and_no_tool_execution(self):
        for name,args in [('architect_system',{'process_name':'Example','objective':'A','constraints':['x'*513]}),('architect_system',{'process_name':'   ','objective':'A'}),('plan_mcp_workflow',{'goal':'Example','available_tools':['x']*21}),('plan_mcp_workflow',{'goal':'Example','available_tools':['   ']}),('diagnose_system',{'process_name':'Example','observed_state':'x'*4001,'expected_state':'A'})]:
            with self.subTest(name=name):
                self.assertTrue(self.call(name,args).get('isError'))
        data=self.call('plan_mcp_workflow',{'goal':'Synthetic','available_tools':['declared-not-executed'],'write_actions_requested':True})['structuredContent']
        self.assertEqual(data['execution'],'NOT_EXECUTED')
        self.assertEqual(data['write_status'],'OWNER_APPROVAL_REQUIRED')

    def test_bool_declarations_are_not_coerced(self):
        data=self.call('plan_mcp_workflow',{'goal':'Example','available_tools':['report'],'write_actions_requested':'true'})
        self.assertTrue(data.get('isError'),data)
        data=self.call('verify_evidence_receipt',{'receipt_id':'Synthetic','artifact_sha256':'a'*64,'quality_gate_status':'GREEN','endpoint_status':'REACHABLE','owner_approval':'true'})
        self.assertTrue(data.get('isError'),data)

    def test_request_at_exact_boundary_still_works(self):
        raw=json.dumps({'jsonrpc':'2.0','id':1,'method':'tools/list','params':{}}).encode()
        response=self.client.post('/mcp',content=raw+b' '*(MAX_MCP_REQUEST_BYTES-len(raw)),headers=HEADERS)
        self.assertEqual(response.status_code,200)
        self.assertEqual(len(decode(response)['result']['tools']),5)

    def test_receipt_requires_all_declared_gates(self):
        self.assertEqual(self.call('verify_evidence_receipt',{'receipt_id':'Synthetic','artifact_sha256':'z'*64,'quality_gate_status':'RED','endpoint_status':'UNREACHABLE','owner_approval':False})['structuredContent']['status'],'DECLARED_FIELDS_BLOCKED')

    def test_oversized_body_blocked_before_parsing(self):
        response=self.client.post('/mcp',content=b'x'*(MAX_MCP_REQUEST_BYTES+1),headers=HEADERS)
        self.assertEqual(response.status_code,413)
        self.assertEqual(response.json(),{'error':'Request too large'})

    def test_streamed_oversize_without_content_length(self):
        response=self.client.post('/mcp',content=(b'x'*65536 for _ in range(3)),headers=HEADERS)
        self.assertEqual(response.status_code,413)

    def test_platform_generated_branch_alias_is_exactly_allowlisted(self):
        env = {"VERCEL_URL": "release-abc.vercel.app", "VERCEL_BRANCH_URL": "release-git-review.vercel.app", "VERCEL_PROJECT_PRODUCTION_URL": "release.vercel.app"}
        with patch.dict("os.environ", env, clear=True):
            self.assertEqual(_hosts(), sorted(env.values()))
            self.assertNotIn("testserver", _hosts())
        with patch.dict("os.environ", {"VERCEL_BRANCH_URL": "*.vercel.app", "VERCEL_URL": "https://bad.vercel.app"}, clear=True):
            self.assertEqual(_hosts(), ["testserver"])

    def test_invalid_host_rejected(self):
        r=self.client.post('/mcp',json={'jsonrpc':'2.0','id':2,'method':'tools/list','params':{}},headers={**HEADERS,'host':'wrong.invalid'})
        self.assertEqual(r.status_code,421)

    def test_invalid_origin_rejected(self):
        r=self.client.post('/mcp',json={'jsonrpc':'2.0','id':2,'method':'tools/list','params':{}},headers={**HEADERS,'origin':'https://wrong.invalid'})
        self.assertEqual(r.status_code,403)


if __name__ == '__main__':
    unittest.main()
