from openai import OpenAI


def main() -> None:
    client = OpenAI(api_key="EMPTY", base_url="http://localhost:8080/v1")
    stream = client.chat.completions.create(
        model="Qwen/Qwen2.5-0.5B-Instruct",
        messages=[
            {"role": "system", "content": "You are an expert MLOps mentor."},
            {"role": "user", "content": "Explain token streaming in 6 short bullets."},
        ],
        temperature=0.2,
        max_tokens=260,
        stream=True,
    )
    for chunk in stream:
        if chunk.choices and chunk.choices[0].delta.content:
            print(chunk.choices[0].delta.content, end="", flush=True)
    print()


if __name__ == "__main__":
    main()
