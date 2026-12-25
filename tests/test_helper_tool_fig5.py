import unittest
from src.helper_tool_fig5 import next_step

class HelperTests(unittest.TestCase):
    def test_initial(self):
        self.assertEqual(next_step({})[0], 'relay')
    def test_a1(self):
        a={'relay':True,'app':True,'temperature_log':True,'user_changes':False}
        self.assertEqual(next_step(a)[1].diagnosis,'A1')
    def test_a2(self):
        a={'relay':True,'app':True,'temperature_log':True,'user_changes':True,'frequent_low':False}
        self.assertEqual(next_step(a)[1].diagnosis,'A2')
    def test_a3(self):
        a={'relay':True,'app':True,'temperature_log':False,'price_anomaly':True}
        self.assertEqual(next_step(a)[1].diagnosis,'A3')
    def test_false_positive(self):
        a={'relay':True,'app':True,'temperature_log':False,'price_anomaly':False}
        self.assertEqual(next_step(a)[1].status,'false_positive')
    def test_connection(self):
        self.assertEqual(next_step({'relay':False})[1].status,'connection_issue')

if __name__ == '__main__': unittest.main()
