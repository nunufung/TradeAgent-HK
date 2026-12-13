"""Production entrypoints may never restore the retired provider from a stale key."""
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class RetiredDeepSeekTests(unittest.TestCase):
    def test_application_no_longer_contains_a_deepseek_endpoint(self):
        files = [*ROOT.glob('*.py'), *(ROOT/'dashboard').rglob('*.py'),
                 *(ROOT/'.github/workflows').glob('*.yml')]
        for path in files:
            with self.subTest(path=path.relative_to(ROOT)):
                content = path.read_text('utf-8')
                self.assertNotIn('api.deepseek.com', content)
                self.assertNotIn('secrets.DEEPSEEK_API_KEY', content)

    def test_dated_news_preview_never_uses_a_model(self):
        from hk_market_briefing import analyse_news
        self.assertEqual(analyse_news([{'id':'one'}], []), ({'selected': []}, 'unavailable'))


    def test_fresh_model_execution_is_blocked_even_with_old_environment(self):
        from unittest.mock import patch
        from hk_adapter import run_market_agent
        from linked_stock_analysis import analyze
        from dashboard.space.research_runner import research
        with patch.dict('os.environ', {'DEEPSEEK_API_KEY': 'stale-placeholder', 'OPENAI_API_KEY': 'stale-placeholder'}):
            with self.assertRaisesRegex(RuntimeError, 'retired'):
                run_market_agent('00700')
            with self.assertRaisesRegex(RuntimeError, 'retired'):
                analyze(['700'], signal_path=Path('unused'), report_path=Path('unused'))
            with self.assertRaisesRegex(RuntimeError, 'retired'):
                research({'code': 'HK.00700'})
