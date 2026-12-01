import importlib.util
import pathlib
import unittest
spec = importlib.util.spec_from_file_location('audit', pathlib.Path(__file__).with_name('verify-release.py'))
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)

class ReleaseAuditTests(unittest.TestCase):
    signature = 'Verifies\nVerified using v2 scheme (APK Signature Scheme v2): true\nSigner #1 certificate SHA-256 digest: ' + audit.CERTIFICATE + '\n'
    badging = "package: name='br.com.rbwone.web' versionCode='24' versionName='1.5.29' compileSdkVersion='35'\ntargetSdkVersion:'35'\nuses-permission: name='android.permission.INTERNET'\n"

    def test_production_identity(self):
        self.assertTrue(audit.inspect(self.signature, self.badging, '1.5.29', 24)['signatureVerified'])

    def test_rejects_substitute_and_multiple_signers(self):
        for signature in [self.signature.replace(audit.CERTIFICATE, 'a'*64), self.signature + 'Signer #2 certificate SHA-256 digest: ' + audit.CERTIFICATE + '\n']:
            with self.assertRaises(ValueError): audit.inspect(signature, self.badging, '1.5.29', 24)

    def test_rejects_debug_old_sdk_new_permission_wrong_version(self):
        for badging in [self.badging+'application-debuggable\n', self.badging.replace("targetSdkVersion:'35'", "targetSdkVersion:'28'"), self.badging+"uses-permission: name='android.permission.READ_SMS'\n", self.badging.replace("versionCode='24'", "versionCode='23'")]:
            with self.assertRaises(ValueError): audit.inspect(self.signature, badging, '1.5.29', 24)

    def test_rejects_missing_v2(self):
        with self.assertRaises(ValueError): audit.inspect(self.signature.replace('): true', '): false'), self.badging, '1.5.29', 24)

if __name__ == '__main__': unittest.main()
