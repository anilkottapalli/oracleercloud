from app.tools.question_library import QuestionLibrary


def test_question_library_summary_has_500_entries():
    library = QuestionLibrary('data/questions/common_questions_library_500.json')
    summary = library.summary()
    assert summary['total_questions'] == 500
    assert summary['modules']['AP'] == 100
    assert summary['modules']['GL'] == 100


def test_question_library_search_returns_ap_match():
    library = QuestionLibrary('data/questions/common_questions_library_500.json')
    result = library.search('unpaid invoices for supplier ABC this month', module_hint='AP', limit=5)
    assert result['total_matches'] >= 1
    assert result['matches'][0]['module'] == 'AP'
