"""Every local module the server imports must be copied into the image (0.6.13-beta11).

beta10 failed to start on HAOS: server.py imported discovery_live, which the Dockerfile did not copy.
"""
import ast
import re
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent


class DockerfileModulesTest(unittest.TestCase):
    def test_all_local_imports_are_copied(self):
        copied = set()
        for line in (HERE / 'Dockerfile').read_text().splitlines():
            if line.startswith('COPY '):
                copied.update(p for p in line.split()[1:-1] if p.endswith('.py'))
        local = {p.name for p in HERE.glob('*.py') if not p.name.startswith('test_')}
        seen, todo = set(), ['server.py']
        while todo:
            name = todo.pop()
            if name in seen:
                continue
            seen.add(name)
            tree = ast.parse((HERE / name).read_text())
            for node in ast.walk(tree):
                mods = []
                if isinstance(node, ast.Import):
                    mods = [a.name.split('.')[0] for a in node.names]
                elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
                    mods = [node.module.split('.')[0]]
                for m in mods:
                    if m + '.py' in local:
                        todo.append(m + '.py')
        missing = sorted(seen - copied)
        self.assertEqual([], missing, f'not copied into the image: {missing}')


if __name__ == '__main__':
    unittest.main()
