import requests
import json

def chat_with_llama():
    """
    This function allows you to chat with the Llama server.
    """
    url = "http://127.0.0.1:8000/completion"
    headers = {"Content-Type": "application/json"}

    try:
        with open("prompt_ia_legal.txt", "r", encoding="utf-8") as f:
            system_prompt = f.read()
    except FileNotFoundError:
        print("Error: prompt_ia_legal.txt not found.")
        return

    system_prompt += "\n\nResponde siempre en español."

    while True:
        prompt = input("You: ")
        if prompt.lower() in ["exit", "quit"]:
            break

        full_prompt = f"{system_prompt}\n\nUsuario: {prompt}\n\nAsistente:"

        data = {
            "prompt": full_prompt,
            "n_predict": 512, # Increased prediction size for longer responses
        }

        try:
            response = requests.post(url, headers=headers, data=json.dumps(data))
            response.raise_for_status()  # Raise an exception for bad status codes

            json_response = response.json()
            full_response = json_response.get("content", "")

            print(f"Llama: {full_response}")

        except requests.exceptions.RequestException as e:
            print(f"An error occurred: {e}")

if __name__ == "__main__":
    chat_with_llama()
