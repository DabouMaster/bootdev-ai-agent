import os
import argparse
import sys
from dotenv import load_dotenv
from openai import OpenAI
from prompts import system_prompt
from call_function import available_functions, call_function


def main():

    load_dotenv()
    api_key = os.environ.get("OPENROUTER_API_KEY")
    if api_key is None:
        raise RuntimeError("api_key was not found")

    client = OpenAI(
        base_url="https://openrouter.ai/api/v1",
        api_key=api_key,
    )

    parser = argparse.ArgumentParser(description="Chatbot")
    parser.add_argument("user_prompt", type=str, help="User prompt")
    parser.add_argument("--verbose", action="store_true", help="Enable verbose output")
    args = parser.parse_args()

    messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": args.user_prompt},
    ]

    # Starting the loop for the agent to be able ot iterate
    total_prompt_tokens = 0
    total_response_tokens = 0
    operation_success = False

    max_iterations = 20
    for _ in range(max_iterations):
        response = client.chat.completions.create(
            model="openrouter/free",
            messages=messages,
            temperature=0,
            tools=available_functions,
        )

        message = response.choices[0].message
        messages.append(message)    
        
        if response.usage is None:
            raise RuntimeError("No usage metadata stored in response")        
        
        total_response_tokens += response.usage.completion_tokens
        total_prompt_tokens += response.usage.prompt_tokens
        
        if message.tool_calls:
            for tool_call in message.tool_calls:
                result_message = call_function(tool_call, verbose=args.verbose)
                messages.append(result_message)
                if not result_message["content"]:
                    raise RuntimeError(
                        f"Function '{tool_call.function.name}({tool_call.function.arguments})' returned empty content"
                    )
                if args.verbose:
                    print(f"-> {result_message['content']}")

        else:
            print(message.content)
            operation_success = True
            break
    
    if args.verbose:
        print(f"User prompt: {args.user_prompt}")
        print(f"Prompt tokens: {total_prompt_tokens}\nResponse tokens: {total_response_tokens}")
    
    if not operation_success:
        print(f"Couldn't find a solution in less than {max_iterations} iterations, aborting.")
        sys.exit(1)


if __name__ == "__main__":
    main()
