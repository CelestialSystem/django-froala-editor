"""Smoke check of the sample project: python sampleproject/smoke.py

Renders the admin add form and the form outside the admin, checks the editor is set up on
both, and checks every /static/ file the pages ask for exists. Exits non-zero on any problem.
"""
import os
import re
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
os.environ['SAMPLE_PROJECT_DB'] = ':memory:'
os.environ['SAMPLE_PROJECT_MEDIA'] = tempfile.mkdtemp(prefix='froala-smoke-')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sampleproject.settings')

import django  # noqa: E402

django.setup()

from django.contrib.auth import get_user_model  # noqa: E402
from django.contrib.staticfiles import finders  # noqa: E402
from django.core.management import call_command  # noqa: E402
from django.test import Client  # noqa: E402

STATIC = re.compile(r'(?:src|href)="/static/([^"?#]+)')


def main():
    call_command('migrate', run_syncdb=True, verbosity=0)
    get_user_model().objects.create_superuser('smoke', 'smoke@example.com', 'smoke-only')
    client = Client()
    client.force_login(get_user_model().objects.get(username='smoke'))

    problems = []
    for url in ('/admin/pages/page/add/', '/'):
        response = client.get(url)
        if response.status_code != 200:
            problems.append('%s returned %s' % (url, response.status_code))
            continue
        html = response.content.decode()
        if 'new FroalaEditor(' not in html:
            problems.append('%s has no editor init script' % url)
        paths = sorted(set(STATIC.findall(html)))
        froala = [p for p in paths if p.startswith('froala_editor/')]
        if not froala:
            problems.append('%s loads no froala_editor static files' % url)
        missing = [p for p in paths if not finders.find(p)]
        problems += ['%s asks for /static/%s, which does not exist' % (url, p) for p in missing]
        print('%s: %d static files, %d from froala_editor, %d missing' % (url, len(paths), len(froala), len(missing)))

    response = client.post('/', {'title': 'Smoke', 'content': '<p>ok</p><script>alert(1)</script>'})
    if response.status_code != 302:
        problems.append('saving a page returned %s' % response.status_code)
    else:
        shown = client.get(response['Location']).content.decode()
        if '<p>ok</p>' not in shown or '<script>alert' in shown:
            problems.append('a saved page was not shown cleaned')

    for problem in problems:
        print('FAIL ' + problem)
    print('OK' if not problems else 'FAILED (%d)' % len(problems))
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main())
