from openai import OpenAI


def main() -> None:
    client = OpenAI(api_key="EMPTY", base_url="http://localhost:8080/v1")
    response = client.chat.completions.create(
        model="Qwen/Qwen2.5-0.5B-Instruct",
        messages=[
            {"role": "system", "content": "You are concise and practical."},
            {
                "role": "user",
                "content": "Give 3 project ideas that use vLLM in production.",
            },
        ],
        temperature=0.3,
        max_tokens=220,
    )
    print(response.choices[0].message.content)


if __name__ == "__main__":
    main()
