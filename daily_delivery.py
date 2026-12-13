"""One concise daily Telegram message after 10:00 HKT analysis, with authorized delayed catch-up."""
from datetime import datetime
import json
import os
from pathlib import Path
import urllib.request
from zoneinfo import ZoneInfo
from daily_budget import RESEARCH_START, DELIVERY_DEADLINE, DELIVERY_LAST_START

HKT = ZoneInfo('Asia/Hong_Kong')

def fallback_summary(now=None, public_option_audit=None, reason=None):
    now = (now or datetime.now(HKT)).astimezone(HKT)
    causes = {'BEFORE_RESEARCH_START': '未到10:00分析時間，四專家未運行',
              'STARTED_AFTER_CUTOFF': '啟動已過研究截止，四專家未運行',
              'INSUFFICIENT_RESEARCH_WINDOW': '剩餘研究時間不足，四專家未運行',
              'MISSING_API_KEY': '研究API未配置，四專家未運行',
              'PROVIDER_RETIRED': '舊 GitHub 模型研究已停用；請查看 ChatGPT 晨卡',
              'RESEARCH_INCOMPLETE': '研究未完成，未形成四專家結論',
              'TACTICAL_REVIEW_INCOMPLETE': '四份分析或短線綜合覆核未齊，未形成有效期權判斷'}
    diagnostic = '研究狀態：' + causes[reason] + '。\n' if reason in causes else ''
    if public_option_audit and public_option_audit.get('status') == 'EOD_RESEARCH_ONLY':
        from public_option_data import brief_lines
        return (f'TradeAgent-HK｜每日期權決策摘要\n研究截至：{now:%Y-%m-%d %H:%M HKT}\n\n' +
                diagnostic + '期權結論：收市合約研究；四分析員研究未完成，暫不開新倉。\n' +
                '\n'.join(brief_lines(public_option_audit, now=now)) + '\n'
                '策略條件：偏多先研究Short Put；偏淡先研究Short Call，須另核對覆蓋／風險；不能單憑成交量決定買賣方向。\n'
                '策略分開：收息21–45 DTE；短線可研究7–30 DTE價差，持倉1–3日。10:00後須核實兩腿報價、費用、最大虧損、事件及資金。\n'
                '持倉：欠當前成本及平倉報價，未能判定止盈／止蝕；一般盈利50–70%止盈、虧損>原權利金100%處理；DTE<21日優先檢查退出。\n'
                '隔夜急升賣Call參考：翌日20–30%止盈，非硬性；須先訂止蝕及時間退出。\n'
                '連線狀態：雲端未連接Mac OpenD，已使用官方公開期權日報後備。\n')
    return (f'TradeAgent-HK｜每日決策摘要\n研究截至：{now:%Y-%m-%d %H:%M HKT}\n\n' +
            diagnostic + '期權結論：研究未完成，未形成四專家交易判斷。\n'
            '本次研究未能在預算或時限內完成，未形成可靠股票及期權推薦。\n'
            '執行原則：香港交易日10:00後覆核報價及資金；收息21–45 DTE，短線7–30 DTE價差另作1–3日判斷，不能把研究故障當成Hold。\n'
            '原策略持倉管理：盈利達原收權利金 50–70% 優先止盈；虧損超過原收權利金 100% 必須處理。\n'
            '急升隔夜Call（候選研究）：Delta<0.10，翌日20–30%止盈；研究未完成，止蝕／時間退出待定，不開新倉。\n'
            '資料狀態：缺失資料未以舊報告或模型推測補足。\n'
            '交易點子：研究未完成。\n技術分析：研究未完成。\n新聞策略：研究未完成。\n'
            '策略回測：N/A，未完成資料覆核。\n組合風險：N/A，未完成持倉覆核。\n'
            '交易日誌：N/A，未完成交易記錄覆核。\n')

def validate_summary(text, *, now=None, recovery=False, allow_late=False):
    now = (now or datetime.now(HKT)).astimezone(HKT)
    if now.time() < RESEARCH_START:
        raise ValueError('Daily reports cannot be sent before 10:00 HKT.')
    if not (recovery or allow_late) and now.time() >= DELIVERY_DEADLINE:
        raise ValueError('11:00 HKT deadline passed; no automatic late report.')
    if f'研究截至：{now:%Y-%m-%d}' not in text or len(text) > 1200:
        raise ValueError('Report is stale or exceeds the concise report limit.')
    if recovery:
        return f'【手動補發｜{now:%Y-%m-%d %H:%M HKT}】\n原晨報未成功送達；本訊息並非準時晨報。\n\n' + text.strip()
    if allow_late and now.time() >= DELIVERY_DEADLINE:
        return f'【延遲補發｜{now:%Y-%m-%d %H:%M HKT}】\n未能於11:00前送達；請按下列實際資料時間覆核，並非準時晨報。\n\n' + text.strip()
    return text.strip()

def main():
    # Workflow uploads a durable day-specific delivery claim BEFORE invoking this.
    # Never retry an ambiguous Telegram send: that could deliver duplicate reports.
    if os.environ.get('DAILY_DELIVERY_CLAIMED') != 'true':
        raise RuntimeError('A durable daily delivery claim is required.')
    now = datetime.now(HKT)
    recovery = os.environ.get('DAILY_MANUAL_RECOVERY') == 'true'
    allow_late = os.environ.get('DAILY_ALLOW_LATE') == 'true'
    if not recovery and now.time() < RESEARCH_START:
        raise ValueError('Daily analysis starts at 10:00 HKT; no earlier report.')
    paths = list(Path('morning_report').rglob('final_summary.txt'))
    text = paths[0].read_text() if len(paths) == 1 else fallback_summary(now)
    try:
        text = validate_summary(text,now=now,recovery=recovery,allow_late=allow_late)
    except ValueError:
        if not (recovery or allow_late) and now.time() >= DELIVERY_DEADLINE:
            raise
        text = validate_summary(fallback_summary(now),now=now,recovery=recovery,allow_late=allow_late)
    token, chat = os.environ['TELEGRAM_BOT_TOKEN'].strip(), os.environ['TELEGRAM_CHAT_ID'].strip()
    if not (recovery or allow_late) and datetime.now(HKT).time() >= DELIVERY_LAST_START:
        raise RuntimeError('Insufficient time for delivery before 11:00 HKT.')
    updating = os.environ.get('DAILY_UPDATE_EXISTING') == 'true'
    payload = {'chat_id':chat,'text':text,'disable_web_page_preview':True}
    if updating:
        prior = json.loads(Path('prior_delivery/delivery_receipt.json').read_text())
        if prior.get('date') != now.date().isoformat() or type(prior.get('message_id')) is not int or prior['message_id'] <= 0:
            raise ValueError('A valid same-day receipt is required to update the earlier notice.')
        payload['message_id'] = prior['message_id']
        payload['text'] = '【更新分析｜取代先前研究未完成通知】\n' + text
    method = 'editMessageText' if updating else 'sendMessage'
    request = urllib.request.Request(f'https://api.telegram.org/bot{token}/{method}',
        data=json.dumps(payload).encode(),
        headers={'Content-Type':'application/json'},method='POST')
    with urllib.request.urlopen(request,timeout=20) as response:
        result=json.loads(response.read())
    if result.get('ok') is not True:
        raise RuntimeError('Telegram rejected the report.')
    Path('delivery_receipt.json').write_text(json.dumps({'date':now.date().isoformat(),'message_id':result['result']['message_id'],'delayed':now.time() >= DELIVERY_DEADLINE,'manual_recovery':recovery,'updated_existing':updating,'sent_at':datetime.now(HKT).isoformat()}))
    print('Daily report updated.' if updating else 'One concise daily report sent.')

if __name__=='__main__':
    import sys
    sys.excepthook=lambda *_:print('Daily delivery stopped; sensitive details omitted.')
    main()


