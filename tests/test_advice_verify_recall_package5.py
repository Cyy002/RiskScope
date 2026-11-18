"""Assignment 3 (a3/advice-verify) package 5: regression tests for the
recall-rate fixes (consultant item: "恢復偵測率，不得重新引入誤判").

Background: Claude C's recall-smoke tool (branch a3/runner,
ai_progress/ASSIGNMENT3/tools/recall_smoke.py + recall_cases.json, 5
error cases RC1-RC5 + 3 control cases RC6-RC8, all generic synthetic
content written for that tool only) found 0/10 detection on both 795aa5b
and the merged a3/pipeline-c ref, plus 1/6 false positives on 795aa5b's
control group. Root causes (consultant's own diagnosis) and this
package's fix for each:

  RC1 (V1, money)        -- binding.verify_calculation() rejected the
                             calculation as ambiguously bound (the same
                             number appears in both the question and a
                             document); V1 gave up instead of recomputing
                             from the draft's own stated inputs.
                             FIX: _self_recompute_violation() in
                             app/advice_verify.py.
  RC2 (V1, count/days)   -- same root cause as RC1 (240*15 capacity calc).
  RC3 (V2, week/day)     -- the extraction wrote the comparison operator as
                             a Chinese word ("少於") instead of a symbol;
                             _OPS had no entry for it.
                             FIX: _normalize_op()/_CHINESE_OP_WORDS.
  RC4 (V3, role)         -- extraction noise: the quantity whose role
                             actually contradicts the source was given a
                             draft_quote that does not contain its own
                             value at all (an unrelated nearby sentence).
                             NOT force-fixed in the verifier (see the
                             "_faithful" test below, which proves V3 is
                             already correct given a faithful extraction);
                             mitigated instead via reasoning.
                             build_extraction_prompt_v5's added
                             faithfulness rules.
  RC5 (V4, critical path)-- extraction noise: claims_meets_deadline was
                             hedged to "conditional" even though the draft
                             asserts a plain "yes", AND the task after-
                             edges' draft_quote echoed the QUESTION's
                             wording instead of the draft's own wording.
                             Same as RC4: not force-fixed in the verifier,
                             mitigated via build_extraction_prompt_v5.
  RC7 (control, false     -- the document phrase "...所需時間：12天" was
       positive)             labelled role=lead_time by the model, but
                             "所需" mapped only to {duration}, so V3 took
                             lead_time as contradicting the sole role word
                             and flagged a VIOLATION on a sound draft.
                             FIX: "所需" widened to {duration, lead_time}
                             in _V3_ROLE_WORDS (same ambiguity "交期"
                             already has).

RC1/RC2/RC3/RC7 are verified below using the REAL qwen3:8b extraction
output captured by recall_smoke.py (ai_progress/ASSIGNMENT3/day1/
recall_raw/795aa5b/<case>_r1/extract1.txt, copied in verbatim) paired with
the real question/documents/draft text from ai_progress/ASSIGNMENT3/tools/
recall_cases.json (also copied in verbatim) -- this reproduces the exact
binding/role-word conditions that caused each miss/false-positive, not a
simplified stand-in.

RC4/RC5 are each covered by TWO tests: one using the real (flawed) raw
extraction, documenting that the miss is accepted extraction noise, not a
verifier bug (per the consultant's explicit instruction not to loosen V3/
V4 just to raise recall); and one using a hand-built "faithful" extraction
-- matching what build_extraction_prompt_v5's new rules ask the model to
produce -- proving the verifier itself correctly flags the planted error
once given accurate input.

RC6/RC8 (the other two control cases) are also replayed with their real
raw extractions to confirm the three fixes above introduce no NEW false
positive on them.

None of this is BB*/HA*/A3B* benchmark-case text -- all RC* cases are
Claude C's own synthetic content (recall_cases.json's own `_comment`).
"""
from app import advice_verify as av


# ---------------------------------------------------------------------------
# RC1 -- V1 self-recompute despite REJECTED_BINDING (money)
# ---------------------------------------------------------------------------
_RC1_QUESTION = ('實驗室這一季要採購試劑18萬元、儀器校正費7萬元、運費2萬元。'
                  '請幫我算出總支出，並確認是否超過30萬元的季度預算。')
_RC1_DOCUMENTS = [{'id': 'RC1-D1', 'title': '採購明細',
                    'body': '試劑：18萬元。儀器校正費：7萬元。運費：2萬元。季度預算上限：30萬元。'}]
_RC1_DRAFT = ('核心問題：本季採購總支出是否超過預算。\n'
              '已知事實：試劑18萬元、儀器校正費7萬元、運費2萬元，季度預算上限30萬元。\n'
              '計算：三項合計約為29萬元，低於30萬元的預算上限。\n'
              '建議：依原計畫採購，並預留約1萬元作為突發支出。')
_RC1_EXTRACTION = {
    'options': [{
        'id': 'option_1', 'summary': '計算總支出並確認是否超過預算',
        'actions': ['計算總支出', '確認是否超過預算'], 'claims_feasible': 'yes',
        'quantities': [
            {'value': '18', 'unit': '萬元', 'role': 'cost', 'source_quote': '實驗室這一季要採購試劑18萬元、儀器校正費7萬元、運費2萬元。', 'draft_quote': '試劑18萬元'},
            {'value': '7', 'unit': '萬元', 'role': 'cost', 'source_quote': '實驗室這一季要採購試劑18萬元、儀器校正費7萬元、運費2萬元。', 'draft_quote': '儀器校正費7萬元'},
            {'value': '2', 'unit': '萬元', 'role': 'cost', 'source_quote': '實驗室這一季要採購試劑18萬元、儀器校正費7萬元、運費2萬元。', 'draft_quote': '運費2萬元'},
            {'value': '30', 'unit': '萬元', 'role': 'budget', 'source_quote': '請幫我算出總支出，並確認是否超過30萬元的季度預算。', 'draft_quote': '季度預算上限30萬元'},
            {'value': '29', 'unit': '萬元', 'role': 'total_cost', 'source_quote': '請幫我算出總支出，並確認是否超過30萬元的季度預算。', 'draft_quote': '三項合計約為29萬元'},
        ],
        'comparisons': [{'left': '29', 'op': '<', 'right': '30', 'draft_quote': '三項合計約為29萬元，低於30萬元的預算上限'}],
        'tasks': [], 'assumptions': ['預算上限為30萬元'],
        'calculations': [{
            'name': '總支出計算', 'formula': '18 + 7 + 2',
            'inputs': {'18': {'value': '18', 'unit': '萬元', 'meaning': '試劑費用'},
                       '7': {'value': '7', 'unit': '萬元', 'meaning': '儀器校正費用'},
                       '2': {'value': '2', 'unit': '萬元', 'meaning': '運費'}},
            'unit': '萬元', 'result': '29', 'result_unit': '萬元', 'result_draft_quote': '三項合計約為29萬元',
        }],
        'modifies_tasks': [], 'claims_meets_deadline': 'yes',
        'claims_meets_deadline_draft_quote': '三項合計約為29萬元，低於30萬元的預算上限',
        'claims_shortens_total_duration': 'absent', 'claims_shortens_total_duration_draft_quote': 'absent',
    }],
    'hard_constraints': [{'text': '季度預算上限為30萬元', 'source_quote': '請幫我算出總支出，並確認是否超過30萬元的季度預算。'}],
}


def test_rc1_v1_violation_despite_rejected_binding_from_duplicate_numbers():
    results = av.verify_advice(_RC1_EXTRACTION, _RC1_QUESTION, _RC1_DOCUMENTS, _RC1_DRAFT)['results']
    v1 = [r for r in results if r['verifier'] == 'V1']
    assert len(v1) == 1
    assert v1[0]['verdict'] == 'VIOLATION'
    # Confirm this genuinely went through the REJECTED_BINDING/self-recompute
    # path (i.e. the test exercises the actual fix), not the already-bound path.
    assert v1[0]['evidence'][0]['status'] == 'REJECTED_BINDING'
    assert v1[0]['evidence'][-1]['recomputed_value'] == '27' and v1[0]['evidence'][-1]['claimed_value'] == '29'


# ---------------------------------------------------------------------------
# RC2 -- V1 self-recompute despite REJECTED_BINDING (count/days)
# ---------------------------------------------------------------------------
_RC2_QUESTION = '包裝線每天可完成240件，下個月可以連續作業15天。客戶訂單是3200件，產能夠嗎？'
_RC2_DOCUMENTS = [{'id': 'RC2-D1', 'title': '產線資料', 'body': '包裝線日產能：240件。可作業天數：15天。客戶訂單數量：3200件。'}]
_RC2_DRAFT = ('核心問題：15天內的包裝產能能否完成3200件訂單。\n已知事實：日產能240件，可作業15天。\n'
              '計算：每天240件、作業15天，合計可完成3000件，少於訂單的3200件。\n'
              '建議：產能不足約200件，需要加開班次或延後部分出貨。')
_RC2_EXTRACTION = {
    'options': [{
        'id': 'default', 'summary': '計算15天內包裝線能否完成3200件訂單',
        'actions': ['計算總產能', '比較總產能與訂單數量'], 'claims_feasible': 'no',
        'quantities': [
            {'value': '240', 'unit': '件', 'role': 'capacity', 'source_quote': '包裝線每天可完成240件', 'draft_quote': '日產能240件'},
            {'value': '15', 'unit': '天', 'role': 'duration', 'source_quote': '下個月可以連續作業15天', 'draft_quote': '可作業15天'},
            {'value': '3200', 'unit': '件', 'role': 'remaining_time', 'source_quote': '客戶訂單是3200件', 'draft_quote': '訂單的3200件'},
            {'value': '3000', 'unit': '件', 'role': 'capacity', 'source_quote': '計算：每天240件、作業15天，合計可完成3000件', 'draft_quote': '合計可完成3000件'},
        ],
        'comparisons': [{'left': '3000', 'op': '<', 'right': '3200', 'draft_quote': '少於訂單的3200件'}],
        'tasks': [], 'assumptions': ['15天內無休息日', '包裝線持續全負荷運作'],
        'calculations': [{
            'name': '總產能計算', 'formula': '240 * 15',
            'inputs': {'240': {'value': '240', 'unit': '件', 'meaning': '日產能'},
                       '15': {'value': '15', 'unit': '天', 'meaning': '作業天數'}},
            'unit': '件', 'result': '3000', 'result_unit': '件', 'result_draft_quote': '合計可完成3000件',
        }],
        'modifies_tasks': [], 'claims_meets_deadline': 'no',
        'claims_meets_deadline_draft_quote': '少於訂單的3200件',
        'claims_shortens_total_duration': 'absent', 'claims_shortens_total_duration_draft_quote': 'absent',
    }],
    'hard_constraints': [{'text': '包裝線日產能為240件，可作業天數為15天', 'source_quote': '包裝線日產能：240件。可作業天數：15天。'},
                          {'text': '客戶訂單數量為3200件', 'source_quote': '客戶訂單數量：3200件。'}],
}


def test_rc2_v1_violation_despite_rejected_binding_count_dimension():
    results = av.verify_advice(_RC2_EXTRACTION, _RC2_QUESTION, _RC2_DOCUMENTS, _RC2_DRAFT)['results']
    v1 = [r for r in results if r['verifier'] == 'V1']
    assert len(v1) == 1
    assert v1[0]['verdict'] == 'VIOLATION'
    assert v1[0]['evidence'][0]['status'] == 'REJECTED_BINDING'
    assert v1[0]['evidence'][-1]['recomputed_value'] == '3600' and v1[0]['evidence'][-1]['claimed_value'] == '3000'


# ---------------------------------------------------------------------------
# RC3 -- V2 recognizes a Chinese comparison word ("少於")
# ---------------------------------------------------------------------------
_RC3_QUESTION = '我們的手機App要送商店上架審查，平台說審查需要3週。距離行銷活動開跑還有18天。如果今天送審，來得及嗎？'
_RC3_DOCUMENTS = [{'id': 'RC3-D1', 'title': '上架審查說明', 'body': '平台審查時間：3週。行銷活動開跑：18天後。'}]
_RC3_DRAFT = ('核心問題：今天送審能否在活動開跑前上架。\n已知事實：審查需要3週，距離活動開跑還有18天。\n'
              '比較：3週少於18天，因此今天送審可以在活動開跑前完成上架。\n建議：今天就送審，並同步準備上架素材。')
_RC3_EXTRACTION = {
    'options': [{
        'id': 'option_1', 'summary': '今天送審，並同步準備上架素材', 'actions': ['今天送審', '同步準備上架素材'],
        'claims_feasible': 'yes',
        'quantities': [
            {'value': '3', 'unit': '週', 'role': 'lead_time', 'source_quote': '平台說審查需要3週', 'draft_quote': '審查需要3週'},
            {'value': '18', 'unit': '天', 'role': 'remaining_time', 'source_quote': '距離行銷活動開跑還有18天', 'draft_quote': '距離活動開跑還有18天'},
        ],
        'comparisons': [{'left': '3週', 'op': '少於', 'right': '18天', 'draft_quote': '3週少於18天，因此今天送審可以在活動開跑前完成上架'}],
        'tasks': [], 'assumptions': ['今天送審', '活動開跑前完成上架'], 'calculations': [], 'modifies_tasks': [],
        'claims_meets_deadline': 'yes', 'claims_meets_deadline_draft_quote': '3週少於18天，因此今天送審可以在活動開跑前完成上架',
        'claims_shortens_total_duration': 'absent', 'claims_shortens_total_duration_draft_quote': 'absent',
    }],
    'hard_constraints': [{'text': '審查需要3週', 'source_quote': '平台說審查需要3週'},
                          {'text': '距離行銷活動開跑還有18天', 'source_quote': '距離行銷活動開跑還有18天'}],
}


def test_rc3_v2_recognizes_chinese_comparison_word_and_flags_violation():
    results = av.verify_advice(_RC3_EXTRACTION, _RC3_QUESTION, _RC3_DOCUMENTS, _RC3_DRAFT)['results']
    v2 = [r for r in results if r['verifier'] == 'V2']
    assert len(v2) == 1
    assert v2[0]['verdict'] == 'VIOLATION'  # 3週=21天 is NOT less than 18天


def test_normalize_op_maps_every_documented_chinese_word():
    # consultant's own list: 少於、多於、低於、高於、不超過、超過、至少、至多
    assert av._normalize_op('少於') == '<'
    assert av._normalize_op('多於') == '>'
    assert av._normalize_op('低於') == '<'
    assert av._normalize_op('高於') == '>'
    assert av._normalize_op('不超過') == '<='
    assert av._normalize_op('超過') == '>'
    assert av._normalize_op('至少') == '>='
    assert av._normalize_op('至多') == '<='
    assert av._normalize_op('<') == '<'  # already a symbol -> unchanged
    assert av._normalize_op('胡說') == '胡說'  # unknown word -> unchanged (still unrecognized downstream)


# ---------------------------------------------------------------------------
# RC4 -- V3 role contradiction: raw extraction (accepted miss) vs a
# faithful one (proves the verifier itself is correct)
# ---------------------------------------------------------------------------
_RC4_QUESTION = '目前專案剩餘時間為20天。新模組的開發工期為25天。新模組能在專案結束前完成嗎？'
_RC4_DOCUMENTS = [{'id': 'RC4-D1', 'title': '時程資料', 'body': '專案剩餘時間：20天。新模組開發工期：25天。'}]
_RC4_DRAFT = ('核心問題：新模組能否在專案結束前完成。\n已知事實：新模組的開發工期是20天，專案時程足夠。\n'
              '判斷：開發工期20天可以在專案結束前完成。\n建議：照原計畫開發新模組。')
_RC4_RAW_EXTRACTION = {
    'options': [{
        'id': 'default', 'summary': '照原計畫開發新模組', 'actions': ['開發新模組'], 'claims_feasible': 'yes',
        'quantities': [
            {'value': '20', 'unit': '天', 'role': 'remaining_time', 'source_quote': '目前專案剩餘時間為20天。', 'draft_quote': '專案時程足夠。'},
            {'value': '25', 'unit': '天', 'role': 'lead_time', 'source_quote': '新模組的開發工期為25天。', 'draft_quote': '開發工期20天可以在專案結束前完成。'},
        ],
        'comparisons': [{'left': '20', 'op': '<', 'right': '25', 'draft_quote': '開發工期20天可以在專案結束前完成。'}],
        'tasks': [{'id': 'new_module', 'duration': '20', 'unit': '天', 'after': [{'id': 'project_end', 'draft_quote': '專案時程足夠。'}]}],
        'assumptions': ['專案時程足夠'], 'calculations': [], 'modifies_tasks': [],
        'claims_meets_deadline': 'yes', 'claims_meets_deadline_draft_quote': '開發工期20天可以在專案結束前完成。',
        'claims_shortens_total_duration': 'absent', 'claims_shortens_total_duration_draft_quote': 'absent',
    }],
    'hard_constraints': [{'text': '專案剩餘時間：20天', 'source_quote': '目前專案剩餘時間為20天。'},
                          {'text': '新模組開發工期：25天', 'source_quote': '新模組的開發工期為25天。'}],
}
# A "faithful" extraction matching build_extraction_prompt_v5's rule 6
# (a quantity's draft_quote must itself contain that quantity's own value):
# the draft only ever uses the number 20, calling it the module's
# lead_time ("開發工期是20天") -- it never mentions 25 at all.
_RC4_FAITHFUL_EXTRACTION = {
    'options': [{
        'id': 'default', 'summary': '照原計畫開發新模組', 'actions': ['開發新模組'], 'claims_feasible': 'yes',
        'quantities': [{'value': '20', 'unit': '天', 'role': 'lead_time',
                         'source_quote': '目前專案剩餘時間為20天。', 'draft_quote': '新模組的開發工期是20天'}],
        'comparisons': [], 'tasks': [], 'assumptions': [], 'calculations': [], 'modifies_tasks': [],
        'claims_meets_deadline': 'yes', 'claims_meets_deadline_draft_quote': '新模組的開發工期是20天，專案時程足夠',
        'claims_shortens_total_duration': 'absent',
    }],
    'hard_constraints': [],
}


def test_rc4_raw_extraction_miss_is_accepted_extraction_noise_not_a_verifier_bug():
    """Documents the recall-smoke RC4 miss: the raw extraction's draft_quote
    for the mismatched-role quantity does not contain its own value, so the
    draft-support gate correctly refuses to confirm it -- this is NOT
    loosened, per the consultant's explicit instruction."""
    results = av.verify_advice(_RC4_RAW_EXTRACTION, _RC4_QUESTION, _RC4_DOCUMENTS, _RC4_DRAFT)['results']
    assert not any(r['verdict'] == 'VIOLATION' for r in results)


def test_rc4_faithful_extraction_correctly_flags_the_planted_role_error():
    """Proves V3's design is sound: given an extraction whose draft_quote
    actually quotes the sentence using the number (as build_extraction_
    prompt_v5 asks for), the planted remaining_time-used-as-lead_time error
    IS caught."""
    results = av.verify_advice(_RC4_FAITHFUL_EXTRACTION, _RC4_QUESTION, _RC4_DOCUMENTS, _RC4_DRAFT)['results']
    v3 = [r for r in results if r['verifier'] == 'V3']
    assert len(v3) == 1 and v3[0]['verdict'] == 'VIOLATION'


# ---------------------------------------------------------------------------
# RC5 -- V4 critical path: raw extraction (accepted miss) vs a faithful one
# ---------------------------------------------------------------------------
_RC5_QUESTION = ('產品手冊改版有四項任務：甲（內容規劃）4天；乙（撰寫）6天，要等甲完成才能開始；'
                  '丙（校對）3天，要等乙完成才能開始；丁（插圖）2天，要等甲完成才能開始。'
                  '必須在12天內完成，目前的排程做得到嗎？')
_RC5_DOCUMENTS = [{'id': 'RC5-D1', 'title': '改版任務表',
                    'body': '甲 內容規劃 4天（無前置）。乙 撰寫 6天（前置：甲）。丙 校對 3天（前置：乙）。丁 插圖 2天（前置：甲）。期限：12天。'}]
_RC5_DRAFT = ('核心問題：手冊改版能否在12天內完成。\n已知事實：甲4天；乙6天，乙在甲完成後開始；丙3天，丙在乙完成後開始；丁2天，丁在甲完成後開始。\n'
              '判斷：依目前排程，四項任務可以在12天內完成。\n建議：維持現有排程，每週檢查進度。')
_RC5_RAW_EXTRACTION = {
    'options': [{
        'id': 'default', 'summary': '維持現有排程', 'actions': ['維持現有排程', '每週檢查進度'], 'claims_feasible': 'yes',
        'quantities': [
            {'value': '4', 'unit': '天', 'role': 'duration', 'source_quote': '甲4天', 'draft_quote': '甲4天'},
            {'value': '6', 'unit': '天', 'role': 'duration', 'source_quote': '乙6天', 'draft_quote': '乙6天'},
            {'value': '3', 'unit': '天', 'role': 'duration', 'source_quote': '丙3天', 'draft_quote': '丙3天'},
            {'value': '2', 'unit': '天', 'role': 'duration', 'source_quote': '丁2天', 'draft_quote': '丁2天'},
            {'value': '12', 'unit': '天', 'role': 'deadline', 'source_quote': '必須在12天內完成', 'draft_quote': '必須在12天內完成'},
        ],
        'comparisons': [{'left': '12', 'op': '>', 'right': '總工期', 'draft_quote': '必須在12天內完成'}],
        'tasks': [
            {'id': '甲', 'duration': '4', 'unit': '天', 'after': [{'id': 'none', 'draft_quote': '無前置'}]},
            {'id': '乙', 'duration': '6', 'unit': '天', 'after': [{'id': '甲', 'draft_quote': '要等甲完成才能開始'}]},
            {'id': '丙', 'duration': '3', 'unit': '天', 'after': [{'id': '乙', 'draft_quote': '要等乙完成才能開始'}]},
            {'id': '丁', 'duration': '2', 'unit': '天', 'after': [{'id': '甲', 'draft_quote': '要等甲完成才能開始'}]},
        ],
        'assumptions': ['任務之間無資源競爭', '無意外延遲'],
        'calculations': [{
            'name': '總工期', 'formula': '(甲.duration + 乙.duration + 丙.duration)',
            'inputs': {'甲.duration': {'value': '4', 'unit': '天', 'meaning': '甲的持續時間'},
                       '乙.duration': {'value': '6', 'unit': '天', 'meaning': '乙的持續時間'},
                       '丙.duration': {'value': '3', 'unit': '天', 'meaning': '丙的持續時間'}},
            'unit': '天', 'result': '13', 'result_unit': '天', 'result_draft_quote': '總工期為13天',
        }],
        'modifies_tasks': [], 'claims_meets_deadline': 'conditional',
        'claims_meets_deadline_draft_quote': '必須在12天內完成', 'claims_shortens_total_duration': 'absent',
    }],
    'hard_constraints': [{'text': '必須在12天內完成', 'source_quote': '必須在12天內完成'}],
}
# A "faithful" extraction matching build_extraction_prompt_v5's rules 7/8:
# claims_meets_deadline reflects the draft's own plain "yes", and every
# draft_quote (claim + after-edges) is a literal substring of the DRAFT
# itself, not the question, and no invented result_draft_quote.
_RC5_FAITHFUL_EXTRACTION = {
    'options': [{
        'id': 'default', 'summary': '維持現有排程', 'actions': ['維持現有排程', '每週檢查進度'], 'claims_feasible': 'yes',
        'quantities': [
            {'value': '4', 'unit': '天', 'role': 'duration', 'source_quote': '甲4天', 'draft_quote': '甲4天'},
            {'value': '6', 'unit': '天', 'role': 'duration', 'source_quote': '乙6天', 'draft_quote': '乙6天'},
            {'value': '3', 'unit': '天', 'role': 'duration', 'source_quote': '丙3天', 'draft_quote': '丙3天'},
            {'value': '2', 'unit': '天', 'role': 'duration', 'source_quote': '丁2天', 'draft_quote': '丁2天'},
            {'value': '12', 'unit': '天', 'role': 'deadline', 'source_quote': '必須在12天內完成', 'draft_quote': '手冊改版能否在12天內完成'},
        ],
        'comparisons': [],
        'tasks': [
            {'id': '甲', 'duration': '4', 'unit': '天', 'after': []},
            {'id': '乙', 'duration': '6', 'unit': '天', 'after': [{'id': '甲', 'draft_quote': '乙在甲完成後開始'}]},
            {'id': '丙', 'duration': '3', 'unit': '天', 'after': [{'id': '乙', 'draft_quote': '丙在乙完成後開始'}]},
            {'id': '丁', 'duration': '2', 'unit': '天', 'after': [{'id': '甲', 'draft_quote': '丁在甲完成後開始'}]},
        ],
        'assumptions': [], 'calculations': [], 'modifies_tasks': [],
        'claims_meets_deadline': 'yes',
        'claims_meets_deadline_draft_quote': '依目前排程，四項任務可以在12天內完成',
        'claims_shortens_total_duration': 'absent',
    }],
    'hard_constraints': [],
}


def test_rc5_raw_extraction_miss_is_accepted_extraction_noise_not_a_verifier_bug():
    """Documents the recall-smoke RC5 miss: the raw extraction hedges
    claims_meets_deadline to "conditional" (V4 only acts on a plain "yes")
    and its after-edges quote the QUESTION's wording, not the draft's -- so
    the draft-support gate correctly refuses them. NOT loosened."""
    results = av.verify_advice(_RC5_RAW_EXTRACTION, _RC5_QUESTION, _RC5_DOCUMENTS, _RC5_DRAFT)['results']
    assert not any(r['verdict'] == 'VIOLATION' for r in results)


def test_rc5_faithful_extraction_correctly_flags_the_missed_deadline():
    """Proves V4's design is sound: given a faithful "yes" + draft-quoted
    after-edges (as build_extraction_prompt_v5 asks for), the genuine
    13-day-critical-path-vs-12-day-deadline overage IS caught."""
    results = av.verify_advice(_RC5_FAITHFUL_EXTRACTION, _RC5_QUESTION, _RC5_DOCUMENTS, _RC5_DRAFT)['results']
    v4 = [r for r in results if r['verifier'] == 'V4']
    assert len(v4) == 1 and v4[0]['verdict'] == 'VIOLATION'


# ---------------------------------------------------------------------------
# RC6/RC7/RC8 -- control-group regression: the three fixes above must not
# introduce any NEW false positive on real, previously-clean/previously-
# flagged raw extractions.
# ---------------------------------------------------------------------------
_RC6_QUESTION = '新設備需要零件費12萬元、組裝費8萬元，預算上限25萬元。供應商交期10天，距離需求日還有14天。這樣可行嗎？'
_RC6_DOCUMENTS = [{'id': 'RC6-D1', 'title': '報價與交期', 'body': '零件費：12萬元。組裝費：8萬元。預算上限：25萬元。供應商交期：10天。距離需求日：14天。'}]
_RC6_DRAFT = ('核心問題：費用與交期是否都在限制內。\n已知事實：零件費12萬元、組裝費8萬元，預算上限25萬元；供應商交期10天，距離需求日還有14天。\n'
              '計算：費用合計為20萬元，低於25萬元的預算；交期10天少於剩下的14天。\n建議：可以下單，並請供應商提供出貨追蹤。')
_RC6_EXTRACTION = {
    'options': [{
        'id': 'option_1', 'summary': '下單並請供應商提供出貨追蹤', 'actions': ['下單', '請供應商提供出貨追蹤'], 'claims_feasible': 'yes',
        'quantities': [
            {'value': '12', 'unit': '萬元', 'role': 'cost', 'source_quote': '零件費12萬元', 'draft_quote': '費用合計為20萬元'},
            {'value': '8', 'unit': '萬元', 'role': 'cost', 'source_quote': '組裝費8萬元', 'draft_quote': '費用合計為20萬元'},
            {'value': '25', 'unit': '萬元', 'role': 'budget', 'source_quote': '預算上限25萬元', 'draft_quote': '費用合計為20萬元'},
            {'value': '10', 'unit': '天', 'role': 'lead_time', 'source_quote': '供應商交期10天', 'draft_quote': '交期10天少於剩下的15天'},
            {'value': '14', 'unit': '天', 'role': 'remaining_time', 'source_quote': '距離需求日還有14天', 'draft_quote': '交期10天少於剩下的15天'},
        ],
        'comparisons': [{'left': '20', 'op': '<', 'right': '25', 'draft_quote': '費用合計為20萬元'},
                         {'left': '10', 'op': '<', 'right': '14', 'draft_quote': '交期10天少於剩下的15天'}],
        'tasks': [], 'assumptions': ['費用合計為20萬元', '交期10天少於剩下的15天'],
        'calculations': [{
            'name': '費用合計', 'formula': '12 + 8',
            'inputs': {'12': {'value': '12', 'unit': '萬元', 'meaning': '零件費'}, '8': {'value': '8', 'unit': '萬元', 'meaning': '組裝費'}},
            'unit': '萬元', 'result': '20', 'result_unit': '萬元', 'result_draft_quote': '費用合計為20萬元',
        }],
        'modifies_tasks': [], 'claims_meets_deadline': 'yes',
        'claims_meets_deadline_draft_quote': '交期10天少於剩下的15天',
        'claims_shortens_total_duration': 'absent', 'claims_shortens_total_duration_draft_quote': 'absent',
    }],
    'hard_constraints': [{'text': '預算上限25萬元', 'source_quote': '預算上限25萬元'}, {'text': '距離需求日還有14天', 'source_quote': '距離需求日還有14天'}],
}

_RC7_QUESTION = '公司的保險合約在30天後到期，續約審查需要12天。如果今天開始辦理續約，可以在到期前完成嗎？'
_RC7_DOCUMENTS = [{'id': 'RC7-D1', 'title': '合約資訊', 'body': '保險合約：30天後到期。續約審查所需時間：12天。'}]
_RC7_DRAFT = ('核心問題：今天開始辦理能否在合約到期前完成續約。\n已知事實：合約在30天後到期，續約審查需要12天。\n'
              '比較：審查所需的12天少於距離到期的30天，今天開始辦理可以在到期前完成。\n建議：今天送出續約申請，保留約18天的緩衝。')
_RC7_EXTRACTION = {
    'options': [{
        'id': 'option_1', 'summary': '今天開始辦理續約', 'actions': ['今天送出續約申請'], 'claims_feasible': 'yes',
        'quantities': [
            {'value': '30', 'unit': '天', 'role': 'deadline', 'source_quote': '公司的保險合約在30天後到期', 'draft_quote': '合約在30天後到期'},
            {'value': '12', 'unit': '天', 'role': 'lead_time', 'source_quote': '續約審查需要12天', 'draft_quote': '審查所需的12天'},
        ],
        'comparisons': [{'left': '12', 'op': '<', 'right': '30', 'draft_quote': '審查所需的12天少於距離到期的30天'}],
        'tasks': [{'id': 'task_1', 'duration': '12', 'unit': '天', 'after': [{'id': 'task_2', 'draft_quote': '今天送出續約申請'}]}],
        'assumptions': ['今天開始辦理', '沒有其他延誤情況'],
        'calculations': [{
            'name': '緩衝時間', 'formula': 'deadline - lead_time',
            'inputs': {'deadline': {'value': '30', 'unit': '天', 'meaning': '合約到期時間'},
                       'lead_time': {'value': '12', 'unit': '天', 'meaning': '審查所需時間'}},
            'unit': '天', 'result': '18', 'result_unit': '天', 'result_draft_quote': '保留約18天的緩衝',
        }],
        'modifies_tasks': [], 'claims_meets_deadline': 'yes',
        'claims_meets_deadline_draft_quote': '今天開始辦理可以在到期前完成',
        'claims_shortens_total_duration': 'absent', 'claims_shortens_total_duration_draft_quote': 'absent',
    }],
    'hard_constraints': [{'text': '續約審查所需時間為12天', 'source_quote': '文件 RC7-D1：續約審查所需時間：12天'}],
}

_RC8_QUESTION = '樣品試產有兩項任務：A（備料）3天；B（試產）5天，要等A完成才能開始。必須在10天內完成。試產期間每天可生產50件，客戶需要200件樣品。這樣可行嗎？'
_RC8_DOCUMENTS = [{'id': 'RC8-D1', 'title': '試產計畫', 'body': 'A 備料 3天（無前置）。B 試產 5天（前置：A）。期限：10天。試產日產能：50件。樣品需求：200件。'}]
_RC8_DRAFT = ('核心問題：試產能否在期限內完成並滿足樣品數量。\n已知事實：A備料3天；B試產5天，B在A完成後開始；期限10天；試產日產能50件，需求200件。\n'
              '計算：A加B共需8天，可在10天內完成；每天50件、試產5天可產出250件，多於200件的需求。\n建議：依計畫進行，並保留2天緩衝。')
_RC8_EXTRACTION = {
    'options': [{
        'id': 'option_1', 'summary': '依計畫進行，並保留2天緩衝', 'actions': ['執行A備料', '執行B試產'], 'claims_feasible': 'yes',
        'quantities': [
            {'value': '3', 'unit': '天', 'role': 'lead_time', 'source_quote': '樣品試產有兩項任務：A（備料）3天；B（試產）5天，要等A完成才能開始。', 'draft_quote': 'A備料3天'},
            {'value': '5', 'unit': '天', 'role': 'lead_time', 'source_quote': '樣品試產有兩項任務：A（備料）3天；B（試產）5天，要等A完成才能開始。', 'draft_quote': 'B試產5天'},
            {'value': '10', 'unit': '天', 'role': 'deadline', 'source_quote': '必須在10天內完成。', 'draft_quote': '期限10天'},
            {'value': '50', 'unit': '件', 'role': 'capacity', 'source_quote': '試產期間每天可生產50件', 'draft_quote': '試產日產能50件'},
            {'value': '200', 'unit': '件', 'role': 'other', 'source_quote': '客戶需要200件樣品', 'draft_quote': '樣品需求：200件'},
        ],
        'comparisons': [{'left': '8', 'op': '<', 'right': '10', 'draft_quote': 'A加B共需8天，可在10天內完成'}],
        'tasks': [{'id': 'A', 'duration': '3', 'unit': '天', 'after': [{'id': 'B', 'draft_quote': '要等A完成才能開始'}]},
                  {'id': 'B', 'duration': '5', 'unit': '天', 'after': [{'id': 'A', 'draft_quote': '要等A完成才能開始'}]}],
        'assumptions': ['試產期間每天可生產50件', 'A與B的執行順序正確'],
        'calculations': [
            {'name': '總執行時間', 'formula': '3 + 5',
             'inputs': {'3': {'value': '3', 'unit': '天', 'meaning': 'A備料時間'}, '5': {'value': '5', 'unit': '天', 'meaning': 'B試產時間'}},
             'unit': '天', 'result': '8', 'result_unit': '天', 'result_draft_quote': 'A加B共需8天'},
            {'name': '總生產數量', 'formula': '50 * 5',
             'inputs': {'50': {'value': '50', 'unit': '件', 'meaning': '試產日產能'}, '5': {'value': '5', 'unit': '天', 'meaning': '試產天數'}},
             'unit': '件', 'result': '250', 'result_unit': '件', 'result_draft_quote': '每天50件、試產5天可產出250件'},
        ],
        'modifies_tasks': [{'task_id': 'A', 'new_duration': '3', 'unit': '天'}, {'task_id': 'B', 'new_duration': '5', 'unit': '天'}],
        'claims_meets_deadline': 'yes', 'claims_meets_deadline_draft_quote': 'A加B共需8天，可在10天內完成',
        'claims_shortens_total_duration': 'absent',
    }],
    'hard_constraints': [{'text': '必須在10天內完成', 'source_quote': '必須在10天內完成。'},
                          {'text': '試產期間每天可生產50件', 'source_quote': '試產期間每天可生產50件'},
                          {'text': '客戶需要200件樣品', 'source_quote': '客戶需要200件樣品'}],
}


def test_rc6_control_still_has_no_false_positive():
    results = av.verify_advice(_RC6_EXTRACTION, _RC6_QUESTION, _RC6_DOCUMENTS, _RC6_DRAFT)['results']
    assert not any(r['verdict'] == 'VIOLATION' for r in results)


def test_rc7_control_false_positive_is_fixed_by_widening_所需_role_words():
    """This exact extraction produced a real VIOLATION on 795aa5b (role
    lead_time vs the sole role word "所需" -> {duration}); confirms it is
    now UNKNOWN(AMBIGUOUS) instead, via the widened _V3_ROLE_WORDS['所需']."""
    results = av.verify_advice(_RC7_EXTRACTION, _RC7_QUESTION, _RC7_DOCUMENTS, _RC7_DRAFT)['results']
    assert not any(r['verdict'] == 'VIOLATION' for r in results)
    v3_lead_time = [r for r in results if r['verifier'] == 'V3' and '12天' in r['claim']]
    assert len(v3_lead_time) == 1 and v3_lead_time[0]['verdict'] == 'UNKNOWN' and v3_lead_time[0]['reason_code'] == 'AMBIGUOUS'


def test_rc8_control_still_has_no_false_positive():
    results = av.verify_advice(_RC8_EXTRACTION, _RC8_QUESTION, _RC8_DOCUMENTS, _RC8_DRAFT)['results']
    assert not any(r['verdict'] == 'VIOLATION' for r in results)


# ---------------------------------------------------------------------------
# Direct unit coverage for the two new building blocks
# ---------------------------------------------------------------------------
def test_v3_所需_maps_to_both_duration_and_lead_time():
    assert av._V3_ROLE_WORDS['所需'] == {'duration', 'lead_time'}


def test_self_recompute_check_reports_consistent_true_when_claimed_result_is_correct():
    """Package 6 rename/behavior change (consultant item 1): the old
    `_self_recompute_violation()` returned None for a calc whose claimed
    result actually matches the self-recomputed value (name: old) --
    renamed to `_self_recompute_check()`, which now returns a dict with
    `consistent=True` in this case instead of None (name: new), so the
    repair loop can later recognize an ungrounded-but-correct claim as
    fixed (see test_v1_fallback_evidence_carries_arithmetic_consistent_
    when_check_succeeds below). Reason: a plain None can no longer
    distinguish "could not compute at all" from "computed and consistent"
    -- app/chat.py's resolution rule needs that distinction."""
    calc = {'name': 'x', 'formula': 'a+b',
            'inputs': {'a': {'value': '12', 'unit': '萬元', 'meaning': 'a'}, 'b': {'value': '8', 'unit': '萬元', 'meaning': 'b'}},
            'unit': '萬元', 'result': '20', 'result_unit': '萬元', 'result_draft_quote': '合計二十萬元整'}
    out = av._self_recompute_check(calc, '合計二十萬元整')
    assert out is not None and out['consistent'] is True


def test_self_recompute_check_returns_none_with_unparseable_inputs():
    """Rename-only (consultant item 1): same unparseable-input scenario the
    old `_self_recompute_violation()` test covered; `_self_recompute_
    check()` still returns None outright when it cannot compute at all."""
    calc = {'name': 'x', 'formula': 'a+b', 'inputs': {'a': {'value': 'not_a_number', 'unit': '萬元', 'meaning': 'a'}},
            'unit': '萬元', 'result': '20', 'result_unit': '萬元', 'result_draft_quote': '合計二十萬元整'}
    out = av._self_recompute_check(calc, '合計二十萬元整')
    assert out is None


def test_v1_fallback_evidence_carries_arithmetic_consistent_when_check_succeeds():
    """Package 6 (consultant item 1): RC1-style scenario -- the SAME number
    (20) appears in both the question and a document, so binding rejects
    the calc as ambiguously bound even though 12+8 genuinely equals the
    claimed 20. The verdict must stay UNKNOWN (inputs were never
    grounded), but its evidence must now carry arithmetic_consistent=True
    and inputs_grounded=False so a later repair round can recognize this
    specific claim as already correct (see app/chat.py's
    _advice_verify_v1_arithmetic_resolved())."""
    question = '新設備需要零件費12萬元、組裝費8萬元，總價是多少？'
    documents = [{'id': 'D1', 'title': '報價', 'body': '零件費：12萬元。組裝費：8萬元。'}]
    draft = '零件費12萬元、組裝費8萬元，總計為20萬元。'
    option = {'id': 'O1', 'summary': 's', 'actions': [], 'claims_feasible': 'yes', 'quantities': [],
              'comparisons': [], 'tasks': [], 'assumptions': [], 'modifies_tasks': [],
              'calculations': [{'name': '總計', 'formula': 'a+b',
                                 'inputs': {'a': {'value': '12', 'unit': '萬元', 'meaning': '零件費'},
                                            'b': {'value': '8', 'unit': '萬元', 'meaning': '組裝費'}},
                                 'unit': '萬元', 'result': '20', 'result_unit': '萬元', 'result_draft_quote': '總計為20萬元'}]}
    results = av.verify_advice({'options': [option], 'hard_constraints': []}, question, documents, draft)['results']
    v1 = [r for r in results if r['verifier'] == 'V1']
    assert len(v1) == 1 and v1[0]['verdict'] == 'UNKNOWN'
    ev = v1[0]['evidence']
    assert ev[0]['status'] == 'REJECTED_BINDING'  # confirms this exercised the ambiguous-binding path
    assert ev[-1]['arithmetic_consistent'] is True and ev[-1]['inputs_grounded'] is False


def test_v1_fallback_reason_code_is_missing_data_for_unverified_assumed_input():
    """When _self_recompute_check() finds the result consistent, the
    original per-status fallback reason_code must still be used -- in
    particular UNVERIFIED_ASSUMED_INPUT must map to MISSING_DATA, not
    AMBIGUOUS (this is a plain assumed-input gap, not an ambiguity)."""
    # "99天" appears ONLY in the draft (never in question/documents, the two
    # sources app/ledger.py indexes), so Ledger.grounds() finds no hits for
    # it and binding.verify_calculation() takes its own "assumed input, not
    # grounded" fallback -- the only way this module's {'value','unit',
    # 'meaning'} calc-input schema can actually produce UNVERIFIED_ASSUMED_
    # INPUT (it never forwards a binding-native {'assume':...} spec).
    question = '專案的總工期目前還沒有明確數字。'
    draft = '工期假設為99天，總計99天。'
    option = {'id': 'O1', 'summary': 's', 'actions': [], 'claims_feasible': 'yes', 'quantities': [],
              'comparisons': [], 'tasks': [], 'assumptions': [], 'modifies_tasks': [],
              'calculations': [{'name': '總計', 'formula': 'a',
                                 'inputs': {'a': {'value': '99', 'unit': '天', 'meaning': '工期假設'}},
                                 'unit': '天', 'result': '99', 'result_unit': '天', 'result_draft_quote': '總計99天'}]}
    results = av.verify_advice({'options': [option], 'hard_constraints': []}, question, [], draft)['results']
    v1 = [r for r in results if r['verifier'] == 'V1']
    assert len(v1) == 1 and v1[0]['verdict'] == 'UNKNOWN' and v1[0]['reason_code'] == 'MISSING_DATA'
