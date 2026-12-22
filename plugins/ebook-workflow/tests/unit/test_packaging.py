import importlib.util
import tempfile
import unittest
import zipfile
from pathlib import Path
from tests.support import ROOT
from workflow.runtime.contracts import ROLES

class PackagingTests(unittest.TestCase):
    def test_package_contains_two_skills_and_no_runtime_data(self):
        script=ROOT/'scripts/package_plugin.py'
        self.assertTrue(script.is_file(),'packager not implemented')
        spec=importlib.util.spec_from_file_location('package_plugin',script); module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        with tempfile.TemporaryDirectory() as d:
            dest=Path(d)/'plugin.zip'; module.package(ROOT/'plugins/ebook-workflow',dest)
            with zipfile.ZipFile(dest) as z:
                names=z.namelist()
                self.assertEqual(len([n for n in names if n.endswith('/SKILL.md')]),2)
                self.assertIn('ebook-workflow/.claude-plugin/plugin.json',names)
                self.assertEqual(sorted(n.rsplit('/',1)[1][:-3] for n in names if n.startswith('ebook-workflow/agents/') and n.endswith('.md')),sorted(ROLES))
                self.assertFalse(any('.codex' in n or 'plugin.json'==n.rsplit('/',1)[1] and '.claude-plugin' not in n for n in names))
                self.assertFalse(any('/books/' in n or '__pycache__' in n or '.env' in n for n in names))

    def test_claude_manifest_and_marketplace_agree(self):
        import json
        manifest=json.loads((ROOT/'plugins/ebook-workflow/.claude-plugin/plugin.json').read_text(encoding='utf-8'))
        market=json.loads((ROOT/'.claude-plugin/marketplace.json').read_text(encoding='utf-8'))
        self.assertEqual(manifest['name'],'ebook-workflow');self.assertEqual(manifest['version'],'0.3.0')
        entry=next(p for p in market['plugins'] if p['name']=='ebook-workflow')
        self.assertEqual(entry['source'],'./plugins/ebook-workflow');self.assertEqual(entry.get('version'),manifest['version'])
        self.assertIn('name',market['owner'])
        self.assertFalse((ROOT/'plugins/ebook-workflow/.codex-plugin').exists());self.assertFalse((ROOT/'.codex').exists());self.assertFalse((ROOT/'.agents').exists())

    def test_plugin_agents_restrict_web_tools_to_research_roles(self):
        import re
        for role in ROLES:
            text=(ROOT/f'plugins/ebook-workflow/agents/{role}.md').read_text(encoding='utf-8')
            front=re.match(r'---\n(.*?)\n---\n',text,re.S).group(1)
            fields=dict(line.split(':',1) for line in front.splitlines() if ':' in line)
            self.assertEqual(fields['name'].strip(),role);self.assertTrue(fields['description'].strip())
            tools={t.strip() for t in fields['tools'].split(',')}
            self.assertNotIn('Agent',tools);self.assertNotIn('Bash',tools)
            web_allowed=role in ('research','fact-checker')
            self.assertEqual(bool(tools&{'WebSearch','WebFetch'}),web_allowed,role)
            self.assertIn('workflow/roles/',text)
            self.assertEqual(fields.get('model','').strip(),'opus' if role in ('writer','architect','editor') else 'sonnet',role)
            self.assertEqual(fields.get('effort','').strip(),'medium',role)

    def test_workers_are_not_asked_for_what_their_tools_cannot_do(self):
        plugin=ROOT/'plugins/ebook-workflow'
        for path in [*(plugin/'agents').glob('*.md'),plugin/'workflow/roles/common.md']:
            self.assertNotIn('content_hash(SHA-256)',path.read_text(encoding='utf-8'),path.name)
        self.assertNotIn('validation.py',(plugin/'workflow/roles/writer.md').read_text(encoding='utf-8'))
        self.assertNotIn('PDF를 생성',(plugin/'workflow/roles/publisher.md').read_text(encoding='utf-8'))
