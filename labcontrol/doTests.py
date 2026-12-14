#import tests.testSDG as sigTest
#import tests.testTDS as scopeTest
import tests.testVDS as scopeTest
import unittest

if __name__ == '__main__':
    runner = unittest.TextTestRunner()
    runner.run(scopeTest.suite())