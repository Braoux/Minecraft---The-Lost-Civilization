import unittest
from startup_diagnostic import classify,MAX_LOG
class T(unittest.TestCase):
 def test_no_raw(self):
  x=b'TLC_HABITAT_NAMESPACE_LOOPBACK_ONLY\nSpongePowered MIXIN Subsystem\nInvalidInjectionException: /private/player/hidden-secret\n'
  self.assertEqual(classify(x,1),'phase=mixin signature=mixin_target');self.assertNotIn('secret',classify(x,1))
 def test_cases(self):
  for token,sig in [(b'Missing or unsupported mandatory dependencies','loader_dependency'),(b'Attempted to load class net.minecraft.client.Client for invalid dist','wrong_distribution'),(b'NoSuchMethodError','linkage'),(b'UnsatisfiedLinkError','native_library'),(b'Failed to load datapacks','registry'),(b'UnsupportedClassVersionError','jvm'),(b'OutOfMemoryError','resources'),(b'TLC_HABITAT_REFUSED stage=scope','native_guard')]:
   self.assertEqual(classify(b'TLC_HABITAT_NAMESPACE_LOOPBACK_ONLY\n'+token,1),'phase=namespace signature='+sig)
 def test_bounds(self):
  self.assertEqual(classify(b'x'*(MAX_LOG+1),1),'phase=unknown signature=log_limit');self.assertEqual(classify(b'\xff',1),'phase=unknown signature=log_encoding')
 def test_no_signature(self):
  self.assertEqual(classify(b'TLC_HABITAT_SCOPE mode=seed players=0',0),'phase=native_scope signature=protocol')
  self.assertEqual(classify(b'TLC_HABITAT_NAMESPACE_LOOPBACK_ONLY',1),'phase=namespace signature=unknown_failure')
if __name__=='__main__':unittest.main()
