#!/usr/bin/env python3
"""Negative controls for integrity and complete successful test evidence."""
import copy
import gzip
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from unittest import mock

from regression_checks import check_arcore
from regression_checks import FORK, check_results, digest, inside, offline, patches, read_json, snapshots
from youtube_inventory import attach_native_results


class ArCoreTest(unittest.TestCase):
    def setUp(self):
        self.android = '{http://schemas.android.com/apk/res/android}'
        self.base = ET.fromstring("""
            <manifest xmlns:android="http://schemas.android.com/apk/res/android">
              <application>
                <meta-data android:name="com.google.ar.core" android:value="optional"/>
                <meta-data android:name="com.google.ar.core.min_apk_version" android:value="240920000"/>
              </application>
            </manifest>""")
        self.xr = ET.fromstring("""
            <manifest xmlns:android="http://schemas.android.com/apk/res/android">
              <queries><package android:name="com.google.ar.core"/></queries>
              <application/>
            </manifest>""")
        self.modules = {'xr': self.xr, 'base': self.base}
        self.app = self.base.find('application')
        self.minimum = self.app[1]
        self.sdk = ET.Element('manifest')
        ET.SubElement(self.sdk, 'application').append(copy.deepcopy(self.minimum))

    def test_base_pair_works_without_xr(self):
        expected = {'dependency': 'optional', 'minimum_version_modules': ['base'],
                    'minimum_apk_version': 240920000}
        self.assertEqual(check_arcore(self.modules, self.sdk), expected)
        self.assertEqual(check_arcore({'base': self.base}, self.sdk), expected)

    def test_rejected_732_query_does_not_declare_arcore(self):
        self.app.clear()
        self.xr.find('application').append(self.minimum)
        with self.assertRaisesRegex(ValueError, 'optional ARCore'):
            check_arcore(self.modules, self.sdk)

    def test_rejected_742_minimum_only_in_xr(self):
        self.app.remove(self.minimum)
        self.xr.find('application').append(self.minimum)
        with self.assertRaisesRegex(ValueError, 'minimum version'):
            check_arcore(self.modules, self.sdk)

    def test_missing_or_duplicate_minimum(self):
        self.app.remove(self.minimum)
        with self.assertRaisesRegex(ValueError, 'minimum version'):
            check_arcore(self.modules, self.sdk)
        self.app.extend([self.minimum, copy.deepcopy(self.minimum)])
        with self.assertRaisesRegex(ValueError, 'minimum version'):
            check_arcore(self.modules, self.sdk)

    def test_stale_minimum_and_sdk_update(self):
        self.sdk.find('application/meta-data').set(self.android + 'value', '250000000')
        with self.assertRaisesRegex(ValueError, 'minimum version'):
            check_arcore(self.modules, self.sdk)
        self.minimum.set(self.android + 'value', '250000000')
        self.assertEqual(check_arcore(self.modules, self.sdk)['minimum_apk_version'], 250000000)

    def test_invalid_sdk_minimum(self):
        for value in ('', '0', '-1', 'not-a-version'):
            self.sdk.find('application/meta-data').set(self.android + 'value', value)
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, 'SDK manifest'):
                check_arcore(self.modules, self.sdk)

    def test_required_arcore_excludes_cars(self):
        self.base.find('application/meta-data').set(self.android + 'value', 'required')
        with self.assertRaisesRegex(ValueError, 'optional ARCore'):
            check_arcore(self.modules, self.sdk)

    def test_required_camera_excludes_cars(self):
        camera = ET.SubElement(self.base, 'uses-feature',
                               {self.android + 'name': 'android.hardware.camera.ar'})
        for required in (None, 'true'):
            if required:
                camera.set(self.android + 'required', required)
            with self.subTest(required=required), self.assertRaisesRegex(ValueError, 'AR camera'):
                check_arcore(self.modules, self.sdk)
        camera.set(self.android + 'required', 'false')
        check_arcore(self.modules, self.sdk)


class GatesTest(unittest.TestCase):
    def test_repository_integrity(self):
        self.assertEqual(offline()['snapshot_families'], 3)

    def test_path_escape(self):
        for name in ('../key', '/key', 'C:/key', 'a\\key', './key', 'a//key'):
            with self.subTest(name=name), self.assertRaises(ValueError):
                inside(FORK, name)

    def test_patch_tamper_and_duplicate(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / 'build/roadium').mkdir(parents=True)
            (root / 'test.patch').write_bytes(b'reviewed patch')
            row = dict(path='test.patch', sha256=digest(b'reviewed patch'))
            path = root / 'build/roadium/baseline.json'
            path.write_text(json.dumps(dict(patches=[row])), encoding='utf-8')
            patches(root)
            (root / 'test.patch').write_bytes(b'changed patch')
            with self.assertRaisesRegex(ValueError, 'hash mismatch'):
                patches(root)
            path.write_text(json.dumps(dict(patches=[row, row])), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'duplicate'):
                patches(root)

    def test_snapshot_negative_controls(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            revision = 'a' * 40
            plain = b'[Adblock Plus 2.0]\n||ads.invalid^\n'
            data = gzip.compress(plain, mtime=0)
            rows = [dict(file=name+'.txt.gz', source_url='https://raw.githubusercontent.com/uazo/cromite/'+revision+'/filters/'+name+'.txt',
                         canonical_url='https://uazo.github.io/cromite/filters/'+name+'.txt', bytes=len(plain),
                         sha256=digest(plain), gzip_sha256=digest(data), license='GPL-3.0-or-later', attribution='Fixture')
                    for name in ('one', 'two')]
            manifest = dict(format=1, revision=revision, inputs=rows)
            (root / 'README.md').write_text('Test-only attributed data', encoding='utf-8')
            for row in rows:
                (root / row['file']).write_bytes(data)

            def write(value):
                (root / 'manifest.json').write_text(json.dumps(value), encoding='utf-8')
            write(manifest)
            snapshots(root)
            for field, bad in (('gzip_sha256', '0'*64), ('sha256', '0'*64), ('bytes', 0),
                               ('license', ''), ('attribution', ''), ('source_url', 'https://evil.invalid/'),
                               ('canonical_url', 'https://evil.invalid/'), ('file', '../one.txt.gz')):
                broken = copy.deepcopy(manifest)
                broken['inputs'][0][field] = bad
                write(broken)
                with self.subTest(field=field), self.assertRaises(ValueError):
                    snapshots(root)
            write(manifest)
            (root / rows[0]['file']).write_bytes(data[:-1])
            with self.assertRaises(ValueError):
                snapshots(root)

    def test_incomplete_failed_skipped_retried_results(self):
        good = dict(all_tests=['A', 'B'], disabled_tests=[], per_iteration_data=[dict(A=[dict(status='SUCCESS')], B=[dict(status='SUCCESS')])])
        self.assertEqual(check_results(good, ['A', 'B']), 2)
        mutations = []
        for status in ('FAILURE', 'SKIPPED', 'TIMEOUT', 'CRASH'):
            bad = copy.deepcopy(good)
            bad['per_iteration_data'][0]['A'][0]['status'] = status
            mutations.append(bad)
        for change in ('missing', 'retry', 'disabled', 'empty'):
            bad = copy.deepcopy(good)
            if change == 'missing': del bad['per_iteration_data'][0]['B']
            if change == 'retry': bad['per_iteration_data'][0]['A'] *= 2
            if change == 'disabled': bad['disabled_tests'] = ['B']
            if change == 'empty': bad['all_tests'] = []
            mutations.append(bad)
        for bad in mutations:
            with self.subTest(result=bad), self.assertRaises(ValueError):
                check_results(bad, ['A', 'B'])

    def test_native_audit_identity(self):
        inventory = dict(rules=[dict(id='one', url='https://good.invalid/', rule='||ads.invalid^')])
        for actual in ([], [dict(id='one', url='https://evil.invalid/', rule='||ads.invalid^')],
                       [dict(id='one', url='https://good.invalid/', rule='changed')]):
            output = '\n'.join('ROADIUM_YOUTUBE_AUDIT ' + json.dumps(row) for row in actual)
            native = dict(per_iteration_data=[dict(Test=[dict(status='SUCCESS', output_snippet=output)])])
            with self.subTest(actual=actual), self.assertRaises(ValueError):
                attach_native_results(copy.deepcopy(inventory), native)

    def test_optimized_artifact_verifier_fails_closed(self):
        result = subprocess.run([sys.executable, '-O', str(Path(__file__).with_name('verify-artifacts.py')),
                                 '--arch', 'x64'], capture_output=True, text=True)
        self.assertNotEqual(0, result.returncode)
        self.assertIn('requires assertions', result.stderr)

    def test_generated_theme_pages_match_repository(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            bear = root / 'media/test/data/bear.mp4'
            bear.parent.mkdir(parents=True)
            bear.write_bytes(b'media fixture')
            output = root / 'served'
            subprocess.run([sys.executable, str(Path(__file__).with_name('make-fixtures.py')),
                            '--source', str(root), '--output', str(output)], check=True,
                           stdout=subprocess.DEVNULL)
            for page in ('theme-native.html', 'theme-light.html'):
                self.assertEqual((FORK / 'tools/roadium/fixtures' / page).read_bytes(),
                                 (output / page).read_bytes())

    def test_release_rejects_missing_or_offline(self):
        spec = importlib.util.spec_from_file_location('release', Path(__file__).with_name('release-gates.py'))
        release = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(release)
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            with self.assertRaises(FileNotFoundError):
                release.evaluate(root)
            (root / 'suite.json').write_text(json.dumps(dict(status='passed', mode='offline', integrity=offline())), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'offline-only'):
                release.evaluate(root)

    def test_release_artifact_and_manual_bindings(self):
        # Synthetic successful suites isolate packaging/approval contract tests.
        # These records are never written to real acceptance evidence.
        spec = importlib.util.spec_from_file_location('release_test', Path(__file__).with_name('release-gates.py'))
        release = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(release)
        spec2 = importlib.util.spec_from_file_location('runner_test', Path(__file__).with_name('run-regressions.py'))
        runner = importlib.util.module_from_spec(spec2)
        spec2.loader.exec_module(runner)
        integrity = offline()
        plan = read_json(Path(__file__).with_name('regression-plan.json'))
        with tempfile.TemporaryDirectory() as temp, mock.patch('youtube_inventory.attach_native_results'):
            root = Path(temp)

            def write(name, value):
                path = root / name
                path.write_text(json.dumps(value), encoding='utf-8')
                return digest(path.read_bytes())
            offset = integrity['baseline']['roadium_version_code_offset']
            suite = dict(status='passed', mode='full', integrity=integrity, tools=runner.tool_identity(),
                         version_codes={'arm64': 801003702 + offset, 'x64': 801003708 + offset},
                         source_patch_sha256='a'*64, source_overlay_tree='b'*40, results={})
            for name, row in plan['suites'].items():
                results = dict(all_tests=row['tests'], disabled_tests=[],
                               per_iteration_data=[{test: [dict(status='SUCCESS')] for test in row['tests']}])
                sha = write(name+'.json', results)
                suite['results'][name] = dict(sha256=sha, executions=len(row['tests']))
            write('suite.json', suite)
            for arch in ('x64', 'arm64'):
                manifest = read_json(FORK / 'docs/shields/evidence/card08' / (arch+'-build-manifest.json'))
                manifest.update(source_patch_sha256='a'*64, source_overlay_tree='b'*40,
                                source_patches=integrity['baseline']['patches'],
                                version_code=suite['version_codes'][arch],
                                roadium_version_code_offset=integrity['baseline']['roadium_version_code_offset'])
                (root / arch).mkdir()
                for item in manifest['artifacts']:
                    data = (arch + item['file']).encode()
                    (root / arch / item['file']).write_bytes(data)
                    item.update(sha256=digest(data), bytes=len(data))
                    # The historical Card 08 fixture predates script verification.
                    item['bundled_filters']['resources']['IDR_ADBLOCK_SNIPPETS_JS'] = ['fixture.pak']
                write(arch+'-build-manifest.json', manifest)
            write('approvals.json', dict(scope=plan['scope'], excluded_cards=plan['excluded_cards'], gates={}))
            blocked = release.evaluate(root)
            self.assertEqual(blocked['status'], 'blocked')
            self.assertIn('physical_android12_blazer_ev', blocked['blockers'])
            self.assertTrue(any('diagnostic APK' in b for b in blocked['blockers']))
            self.assertTrue(any('AAB upload signature' in b for b in blocked['blockers']))
            approvals = read_json(root / 'approvals.json')
            approvals['binding'] = blocked['binding']
            proof_sha = write('proof.json', dict(test_only=True))
            approvals['gates'] = {gate: dict(status='passed', reviewer='Synthetic', date='2026-10-18',
                                            evidence='proof.json', sha256=proof_sha) for gate in plan['manual_gates']}
            write('approvals.json', approvals)
            # Manual attestations cannot turn diagnostic/unsigned binaries into releases.
            self.assertEqual(release.evaluate(root)['status'], 'blocked')
            for arch in ('x64', 'arm64'):
                manifest = read_json(root / (arch+'-build-manifest.json'))
                for item in manifest['artifacts']:
                    item['certificate_sha256'] = 'c'*64
                    item['jar_signature_status'] = 'verified'
                write(arch+'-build-manifest.json', manifest)
            self.assertEqual(release.evaluate(root)['status'], 'evidence_complete')
            original = read_json(root / 'x64-build-manifest.json')
            for field, value in (('version_code', 801003718), ('packaged_abi', 'arm64-v8a'),
                                 ('compiler_exit', False), ('bundletool_exit', False)):
                with self.subTest(field=field):
                    write('x64-build-manifest.json', {**original, field: value})
                    with self.assertRaisesRegex(ValueError, 'Artifact verification'):
                        release.evaluate(root)
            for field, value in (('certificate_sha256', None), ('certificate_sha256', 'z'*64),
                                 ('apk_signature_v2', False), ('native_abis', ['arm64-v8a']),
                                 ('bundled_filters', {'resources': {'one': ['pack']}})):
                with self.subTest(field=field, value=value):
                    changed = copy.deepcopy(original)
                    apk = next(a for a in changed['artifacts'] if a['file'].endswith('.apk'))
                    if value is None:
                        del apk[field]
                    else:
                        apk[field] = value
                    write('x64-build-manifest.json', changed)
                    with self.assertRaises(ValueError):
                        release.evaluate(root)
            changed = copy.deepcopy(original)
            apk = next(a for a in changed['artifacts'] if a['file'].endswith('.apk'))
            apk['certificate_sha256'] = release.DIAGNOSTIC_CERTIFICATE.upper()
            write('x64-build-manifest.json', changed)
            self.assertEqual(release.evaluate(root)['status'], 'blocked')
            write('x64-build-manifest.json', original)
            incomplete = copy.deepcopy(approvals)
            incomplete['gates'][plan['manual_gates'][0]]['reviewer'] = '  '
            write('approvals.json', incomplete)
            self.assertEqual(release.evaluate(root)['status'], 'blocked')
            approvals['binding']['source_patch_sha256'] = 'd'*64
            write('approvals.json', approvals)
            self.assertEqual(release.evaluate(root)['status'], 'blocked')
            (root / 'x64/ChromePublic.apk').write_bytes(b'tampered')
            with self.assertRaisesRegex(ValueError, 'Artifact bytes changed'):
                release.evaluate(root)


if __name__ == '__main__':
    unittest.main()
