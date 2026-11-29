
import time

from groq import (
    Groq,
    APITimeoutError,
    APIConnectionError,
    RateLimitError,
    InternalServerError,
)

from backend.app.core.config import (
    GROQ_API_KEY,
    GROQ_MODEL,
    validate_config,
)


REQUEST_TIMEOUT = 90
MAX_ATTEMPTS = 3


def get_groq_client():
    validate_config()

    return Groq(
        api_key=GROQ_API_KEY,
        timeout=REQUEST_TIMEOUT,
        max_retries=0
    )


def generate_response(prompt: str) -> str:

    if not isinstance(prompt, str) or not prompt.strip():
        raise ValueError("Prompt cannot be empty.")

    client = get_groq_client()

    for attempt in range(1, MAX_ATTEMPTS + 1):

        try:
            response = client.chat.completions.create(
                model=GROQ_MODEL,
                messages=[
                    {
                        "role": "user",
                        "content": prompt,
                    }
                ],
                temperature=0.3,
            )

            content = response.choices[0].message.content

            if not content:
                raise ValueError("Groq returned an empty response.")

            return content

        except RateLimitError as error:

            if attempt == MAX_ATTEMPTS:
                raise RuntimeError(
                    "Groq token limit reached. Please wait before "
                    "running the request again."
                ) from error

            wait_time = 15 * attempt

            print(
                f"Groq rate limit reached. Waiting {wait_time} seconds "
                f"before retry {attempt + 1}/{MAX_ATTEMPTS}..."
            )

            time.sleep(wait_time)

        except (
            APITimeoutError,
            APIConnectionError,
            InternalServerError,
        ) as error:

            if attempt == MAX_ATTEMPTS:
                raise RuntimeError(
                    f"Groq request failed after {MAX_ATTEMPTS} attempts: "
                    f"{error}"
                ) from error

            wait_time = 2 ** attempt

            print(
                f"Groq connection failed. Retrying in {wait_time} seconds..."
            )

            time.sleep(wait_time)

    raise RuntimeError("Groq request could not be completed.")
