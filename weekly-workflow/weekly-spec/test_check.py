import tempfile
import unittest
from pathlib import Path

from check import check


class WeeklyCheckTests(unittest.TestCase):
    def run_check(self, xml=None, records=None, mapping=None, **kwargs):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'article.xml'
            path.write_text(xml or '<title>测试</title><h1>本周产品</h1>'
                            '<p>🔴 <a href="https://example.com/news">产品发布</a></p>')
            return check(path,
                         records if records is not None else {'A1': {'url': 'https://example.com/news', 'signal': '🔴'}},
                         mapping if mapping is not None else {'A1': {'section': '本周产品', 'signal': '🔴', 'treatment': '主文'}},
                         **kwargs)

    def codes(self, result):
        return {item['code'] for item in result['errors']}

    def test_mechanical_pass_does_not_claim_editorial_pass(self):
        self.assertEqual(self.run_check()['status'], 'mechanical_pass_review_pending')

    def test_omission(self):
        self.assertIn('MISSING_RECORD', self.codes(self.run_check(mapping={})))

    def test_empty_link(self):
        result = self.run_check('<title>测试</title><h1>本周产品</h1><p><a href="">链接1</a></p>')
        self.assertTrue({'LINK_URL', 'LINK_ANCHOR', 'MISSING_SOURCE'} <= self.codes(result))

    def test_signal_change(self):
        result = self.run_check(mapping={'A1': {'section': '本周产品', 'signal': '🟡', 'treatment': '主文'}})
        self.assertIn('RECORD_SIGNAL', self.codes(result))

    def test_source_in_wrong_section(self):
        result = self.run_check('<title>测试</title><h1>别处</h1><p><a href="https://example.com/news">产品发布</a></p>'
                                '<h1>本周产品</h1><p>🔴 文字</p>')
        self.assertIn('SOURCE_SECTION', self.codes(result))

    def test_missing_image(self):
        result = self.run_check('<title>测试</title><h1>本周产品</h1>'
                                '<p><a href="https://example.com/news">产品发布</a></p><img src="./absent.png"/>')
        self.assertIn('IMAGE_MISSING', self.codes(result))

    def test_lark_local_path_attribute(self):
        result = self.run_check('<title>测试</title><h1>本周产品</h1>'
                                '<p><a href="https://example.com/news">产品发布</a></p>'
                                '<img path="@./absent.png" caption="AI生成概念图"/>')
        self.assertIn('IMAGE_MISSING', self.codes(result))
        self.assertNotIn('IMAGE_SRC', self.codes(result))

    def test_language_is_warning_not_guilt(self):
        result = self.run_check('<title>测试</title><h1>本周产品</h1>'
                                '<p><a href="https://example.com/news">产品发布</a>值得关注</p>')
        self.assertFalse(result['errors'])
        self.assertEqual(result['warnings'][0]['code'], 'LANGUAGE_REVIEW')

    def test_delivery_requires_specific_reviews(self):
        self.assertIn('REVIEW_REQUIRED', self.codes(self.run_check(delivery=True)))

    def test_bad_xml(self):
        self.assertIn('XML', self.codes(self.run_check('<title>坏文档')))

    def test_editorial_leak_catches_aggregation_phrasing(self):
        result = self.run_check('<title>测试</title><h1>本周产品</h1>'
                                '<p>周末补充的<a href="https://example.com/news">产品发布</a>（补读）</p>')
        self.assertIn('EDITORIAL_LEAK', self.codes(result))
        leaked = {item['location'] for item in result['errors'] if item['code'] == 'EDITORIAL_LEAK'}
        self.assertEqual(leaked, {'周末补充', '补读'})


if __name__ == '__main__':
    unittest.main()
