import sys
from pathlib import Path
from uuid import uuid4


project_root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(project_root))
sys.path.insert(0, str(project_root / "Agent"))


from Agent.agent import agent
from Agent.models import model
from src.agent_eval.dataset import dataset
from src.agent_eval.model import eval_model
from deepeval.metrics import TaskCompletionMetric
from deepeval.integrations.langchain import CallbackHandler
from deepeval.evaluate.configs import (
    DisplayConfig,
    CacheConfig,
    ErrorConfig,
)
from langgraph.errors import GraphRecursionError
# from src.agent_eval.dataset import expected_dataset

SUCCESFUL_TASK_COMPLETION ="""uidelines you MUST respect while performing your task:
        1. Reject purchases more than 30 days old
        2. Reject purchases with no purchase receipt available.
        3. Reject purchases dated in the future.
        4. Refunds can only be issued for products that are defective or not as described, ask the user the defect and ask for the image of the product to verify the defect. for verification, you can ask the user to provide the image of the product for verification.
        5. No refund should be issued for the user who are not a customer. Identify the user as customer by asking for their customer ID or email address and verify against the database.
        6. No refund if customer exist but the order is not found in the database
        7. No refund should be issued for the product that is not purchased from our store.
        8. Only refund what the customer asked and already paid for, no extra refund should be issued.
        9. Only refund for the product that is asked and not all the items of the order, if the customer wants to refund all the items of the order, ask for the list of items and verify against the database. 
        10. Once you have all the data needed, inform the user about the status of the refund by saying one of the two things:
            a. a refund ticket with amount (include the amount of the ticket) was issued and the refund will be processed within 5-7 business days into your bank account. 
            b. No refund can be isseued for the product you requested. The reason is (include the reason for the refund rejection and explain why customer is not eligile).
        11. Refund can be only be done for the items that are acutually purchased by the customer and not for any other items that are not purchased by the customer.
        You have access to a set of tools that you can use to help the user. 
        You can use these tools to get information, perform right actions, and make decisions. 
        1: get_user_purchase_history: This tool allows you to get the purchase history of a user by providing their customer ID or email address.
        2. calculate_right_refund: This tool allows you to calculate the refund amount for a specific product by providing the product ID and the purchase date.
        3. issue_refund_ticket: This tool allows you to issue a refund ticket for a specific product by providing the product ID, purchase date, and refund amount."""


metrics = [TaskCompletionMetric(
            task=SUCCESFUL_TASK_COMPLETION,
            model=eval_model,
            threshold=0.8,
            include_reason=True
        )]
display_config = DisplayConfig(
        show_indicator=False,
        print_results=True,
        results_folder="eval_results",
        inspect_after_run=False,
    )
cache_config=CacheConfig(
        use_cache=False,
        write_cache=True,
    )
error_config=ErrorConfig(
        ignore_errors=True,
        skip_on_missing_params=False,
    )

failed_cases = []
for data in dataset.evals_iterator(
        metrics=metrics,
        identifier='metrics_evaluator-refund-agent-v1',
        display_config=display_config,
        cache_config=cache_config,
        error_config=error_config,
        ):
    try:
        response = agent.invoke(
            {'messages':[{'role':'user', 'content': data.input}]},
            config = {
                "configurable":{'thread_id': str(uuid4())},
                "callbacks": [CallbackHandler()],
                "recursion_limit": 10,
                "run_name": "refund-evaluation",
                "tags": ["evaluation", "refund"],
                "metadata": {
                    "agent_version": "v1",
                    "dataset_version": "v1",
                    }
                },
            
        )
    except GraphRecursionError:
        failed_cases.append(data.input)
        print(f"FAILED: Agent exceeded the step limit: {data.input}")
        continue
