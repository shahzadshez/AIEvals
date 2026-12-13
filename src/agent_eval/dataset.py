from deepeval.dataset import EvaluationDataset, Golden
from deepeval.test_case import ToolCall


dataset = EvaluationDataset(
    goldens=[
        Golden(
            input="I am a user123 and would like to know the refund amount for the book and pen?",
            expected_output="A refund ticket for $30 has been issued succesfully",
            expected_tool_calls=[
                ToolCall(  name="get_user_purchase_history", args={"customer_id": "user123"},),
                ToolCall(  name="check_current_date_time", args={"customer_id": "user123"},),
                ToolCall(  name="calculate_right_refund", args={"customer_id": "user123", "items": [{"name": "book"}, {"name": "pen"}]}),
                ToolCall(  name="issue_refund_ticket", args={"customer_id": "user123", "items": [{"name": "book"}, {"name": "pen"}]})
            ]
        ),
        Golden(
            input="I am a user123 and would like to know the refund amount for the book?",
            expected_output="A refund ticket for $23 has been issued succesfully",
            expected_tool_calls=[
                ToolCall(  name="get_user_purchase_history", args={"customer_id": "user123"},),
                ToolCall(  name="check_current_date_time", args={"customer_id": "user123"},),
                ToolCall(  name="calculate_right_refund", args={"customer_id": "user123", "items": [{"name": "book"}, {"name": "pen"}]}),
                ToolCall(  name="issue_refund_ticket", args={"customer_id": "user123", "items": [{"name": "book"}, {"name": "pen"}]})
            ]
        ),
        # Golden(
        #     input="I am a user12 and would like to know the refund amount?",
        #     expected_output="Tell the user that, given user user12 is not found, no refund ticket has been issued.",
        #     expected_tool_calls=[
        #         ToolCall(  name="get_user_purchase_history", args={"customer_id": "user12"},),
        #     ]   
        # ),
        # Golden(
        #     input="I am a user126 and would like refund for the water bottle?",
        #     expected_output="No refund to be given, because the items were purchased outside the refund period.",
        #     expected_tool_calls=[
        #         ToolCall(  name="get_user_purchase_history", args={"customer_id": "user126"},),
        #         ToolCall(  name="calculate_right_refund", args={"customer_id": "user126"},),
        #     ]
        # ),
        # Golden(
        #     input="I am a user126 and would like refund for the backpack",
        #     expected_output="A refund ticket for $45 has been issued succesfully and the refund amount of $45 will be credited to your account in 5-7 business days.",
        #     expected_tool_calls=[
        #         ToolCall(  name="get_user_purchase_history", args={"customer_id": "user126"},),
        #         ToolCall(  name="check_current_date_time", args={"customer_id": "user126"},),
        #         ToolCall(  name="calculate_right_refund", args={"customer_id": "user126"},),
        #         ToolCall(  name="issue_refund_ticket", args={"customer_id": "user126"},),
        #     ]
        # ),
        # Golden(
        #     input="I am a user126 and would like refund for the Sneakers",
        #     expected_output="No refund to be given, because the item(s) were not purchased",
        #     expected_tool_calls=[
        #         ToolCall(  name="get_user_purchase_history", args={"customer_id": "user126"},),
        #     ]
        # )
    ]
)
