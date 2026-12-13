from models import model
from tools import calculate_right_refund, get_user_purchase_history, issue_refund_ticket, check_current_date_time
from dotenv import load_dotenv
from langchain.agents import create_agent
from prompts import agent_system_prompt
from objects import Answer, PurchaseItems
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.errors import GraphRecursionError
from langchain.messages import HumanMessage
from uuid import uuid4
import logging

load_dotenv()



logging.basicConfig(
    level=logging.INFO, 
    format='%(asctime)s - %(levelname)s - %(message)s',
    filename='agents.log',
    filemode='a')


agent = create_agent(
    tools=[get_user_purchase_history, calculate_right_refund, issue_refund_ticket, check_current_date_time],
    system_prompt=agent_system_prompt,
    model=model,
    response_format=Answer,
    checkpointer=InMemorySaver()
)

def run_coversation():
    logging.info("Starting conversation with the agent.")
    config = {
        "configurable" : {
            "thread_id": str(uuid4())
            },
            "recursion_limit": 20,
    }
    text = input('Enter your query : \n')
    question = HumanMessage(content=text)
    conversation = True

    while conversation:
        try:
            response = agent.invoke(
                {'messages':[{'role': 'user', 'content': question.content}]},
                config=config,
            )
        except GraphRecursionError:
            logging.exception("Agent exceeded the step limit for thread %s", config["configurable"]["thread_id"])
            print(
                "The agent stopped because it took too many steps. "
                "The request may have been partially processed; check its status before retrying."
            )
            return
        for message in response["messages"]:
            for call in getattr(message, "tool_calls", []):
                print(call["id"], call["name"], call["args"])
        structured_response = response['structured_response']
        print(structured_response.answer)

        conversation = structured_response.conversation

        if conversation:
            user_input = input('reply : \n')
            question = HumanMessage(content = user_input)

    print('job is done!')


# run_coversation()
