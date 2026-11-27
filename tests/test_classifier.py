from tabule.classifier import build_choices, build_instructions, decide
from tabule.decisions import ChoiceAnswer


def test_build_choices_ignores_options_without_description():
    result = build_choices(["RECUSA X", "OUTRA"], {"RECUSA X": "", "OUTRA": "descrição"})
    assert result.values == ["OUTRA"]
    assert result.items == [{"value": "OUTRA", "description": "descrição"}]
    assert result.ignored == ["RECUSA X"]


def test_build_choices_keeps_order_from_chatwoot():
    result = build_choices(["B", "A"], {"A": "da A", "B": "da B"})
    assert result.values == ["B", "A"]
    assert result.items == [{"value": "B", "description": "da B"}, {"value": "A", "description": "da A"}]
    assert result.ignored == []


def test_build_choices_allows_no_usable_options():
    result = build_choices(["A", "B"], {"A": " ", "B": ""})
    assert result.values == []
    assert result.items == []
    assert result.ignored == ["A", "B"]


def test_instructions_mention_excluded_options_and_refusal():
    text = build_instructions("Pós-graduação.", excluded=["FORA DE USO"])
    assert "Pós-graduação." in text
    assert "fora de uso: FORA DE USO" in text
    assert "recuse a classificação" in text
    assert "fora de uso" not in build_instructions("Pós-graduação.")


def test_refusal_goes_to_review():
    outcome = decide(ChoiceAnswer(refused=True, choice=None, confidence=None), valid_values=["A", "B"], threshold=0.8)
    assert outcome.action == "review"


def test_value_outside_chatwoot_list_goes_to_review():
    outcome = decide(ChoiceAnswer(False, "Z", 0.99), valid_values=["A", "B"], threshold=0.8)
    assert outcome.action == "review"


def test_low_confidence_goes_to_review():
    outcome = decide(ChoiceAnswer(False, "A", 0.5), valid_values=["A", "B"], threshold=0.8)
    assert outcome.action == "review"
    assert outcome.choice == "A"


def test_confident_valid_choice_is_accepted():
    outcome = decide(ChoiceAnswer(False, "A", 0.9), valid_values=["A", "B"], threshold=0.8)
    assert outcome.action == "accept"
    assert outcome.choice == "A"
