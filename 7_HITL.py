# Human in the loop

from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langchain_groq import ChatGroq
from langgraph.checkpoint.memory import MemorySaver
from typing import Annotated
from langchain_core.tools import tool
from langgraph.prebuilt import ToolNode, tools_condition
from IPython.display import Image, display

# HUman in loop
from langgraph.types import interrupt, Command

from dotenv import load_dotenv
import os
load_dotenv()
os.environ["GOOGLE_API_KEY"] = os.getenv("gemini_api_key")
os.environ["GROQ_API_KEY"] = os.getenv("GROQ_API_KEY")

llm = ChatGroq(model="openai/gpt-oss-120b",
                temperature=0)
memory = MemorySaver()


class State(TypedDict):
    messages: Annotated[list, add_messages]



@tool
def get_stock_price(symbol: str) -> float:


    """Return the current stock price for the given stock symbol.
    param symbol : stock symbol
    output: current price of the stock
    """

    return {
        "MSFT": 200.3,
        "AAPL": 100.4,
        "AMZN": 150.3,
        "RIL": 83
    }.get(symbol, 0.0)

#  tools to buy stock
@tool
def buy_stocks(symbol:str, quantity: int, total_price: float)-> str:
    "Buy stocks given the stock symbol and quantity"

    decision = interrupt(f"Approve buying {quantity} {symbol}  stocks for ${total_price:.2f}")

    if decision == "yes":
        return f"You bought {quantity} shares of {symbol} for a total price of {total_price}"
    else:
        return "Buying declined"



tools = [get_stock_price, buy_stocks]

llm_with_tools = llm.bind_tools(tools)


def chatbot(state: State)-> State:
    return {"messages": [llm_with_tools.invoke(state["messages"])]}

builder = StateGraph(State)

builder.add_node(chatbot)
builder.add_node("tools", ToolNode(tools))

builder.add_edge(START, "chatbot")
builder.add_conditional_edges("chatbot",
                              tools_condition)
# builder.add_edge("chatbot", END)
builder.add_edge("tools", "chatbot")

graph = builder.compile(checkpointer=memory)


display(Image(graph.get_graph().draw_mermaid_png()))

config = {
    "configurable": {"thread_id": "1234"}
}

message = {"role":"user",
           "content":  "if i want to know 50 RIL stock what is total amount"}
response = graph.invoke({"messages":[message]}, config=config)
print(response["messages"][-1].content)


message = {"role":"user",
           "content":  "buy the 50 stocks of RIL"}
response = graph.invoke({"messages":[message]},config=config)
# print(response["messages"][-1].content)
print(response.get("__interupt__"))
decision = input("Approve (yes/no): ")

response = graph.invoke(Command(resume=decision), config=config)
print(response["messages"][-1].content)
