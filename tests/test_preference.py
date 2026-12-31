from unittest.mock import patch

from toolbench.tooleval.evaluators.registered_cls.rtl import (
    AnswerStatus,
    ReinforceToolLearningEvaluator,
)


def test_precomputed_status_follows_answer_across_samples():
    evaluator = object.__new__(ReinforceToolLearningEvaluator)
    evaluator.fn_completions = evaluator.normalized_openai_completions
    answers = [
        {"final_answer": text, "answer_details": text}
        for text in ("wrong", "solved")
    ]
    statuses = [AnswerStatus.Unsolved, AnswerStatus.Solved]
    orders = iter(([1, 0], [0, 1]))

    def shuffle(indices):
        indices[:] = next(orders)

    with patch("random.shuffle", shuffle):
        winners = evaluator.annotate_preference(
            "question", [], answers, multisample=True, sample_n=2, answer_statuss=statuses
        )
    assert winners == [1, 1]
    assert statuses == [AnswerStatus.Unsolved, AnswerStatus.Solved]


def test_selected_position_maps_back_to_original_answer():
    def select_first(task, answers, task_status, statuses):
        return 0

    evaluator = object.__new__(ReinforceToolLearningEvaluator)
    evaluator.fn_completions = select_first
    answers = [{"final_answer": s, "answer_details": s} for s in "abc"]

    def rotate(indices):
        indices[:] = [1, 2, 0]

    with patch("random.shuffle", rotate):
        assert evaluator.annotate_preference("question", [], answers) == 1
