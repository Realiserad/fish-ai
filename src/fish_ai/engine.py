# -*- coding: utf-8 -*-

import logging
import textwrap
from itertools import islice
from logging.handlers import RotatingFileHandler, SysLogHandler
from os import R_OK, access, environ
from os.path import exists, expanduser, expandvars, isfile
from platform import mac_ver, system
from re import match
from subprocess import DEVNULL, PIPE, Popen, run
from sys import argv
from time import time_ns

from binaryornot.check import is_binary

from fish_ai.config import get_config
from fish_ai.redact import redact

logger = logging.getLogger()

if exists("/dev/log"):
    # Syslog on Linux
    handler = SysLogHandler(address="/dev/log")
    logger.addHandler(handler)
elif exists("/var/run/syslog"):
    # Syslog on macOS
    handler = SysLogHandler(address="/var/run/syslog")
    logger.addHandler(handler)

if log_file := get_config("log"):
    handler = RotatingFileHandler(
        expanduser(log_file), backupCount=0, maxBytes=1024 * 1024
    )
    logger.addHandler(handler)

if get_config("debug") == "True":
    logger.setLevel(logging.DEBUG)
else:
    logger.setLevel(logging.INFO)


def get_logger():
    return logger


def get_args():
    return list.copy(argv[1:])


def get_os():
    if system() == "Linux":
        if isfile("/etc/os-release"):
            with open("/etc/os-release") as f:
                for line in f:
                    if line.startswith("PRETTY_NAME="):
                        return line.split("=")[1].strip('"')
        return "Linux"
    if system() == "Darwin":
        return "macOS " + mac_ver()[0]
    return "Unknown"


def get_manpage(command):
    try:
        get_logger().debug(
            'Retrieving manpage for command "{}"'.format(command)
        )
        helppage = run(
            ["fish", "-c", command + " --help"], stdout=PIPE, stderr=DEVNULL
        )
        if helppage.returncode == 0:
            output = helppage.stdout.decode("utf-8")
            if len(output) > 2000:
                return output[:2000] + " [...]"
            else:
                return output
        return "No manpage available."
    except Exception as e:
        get_logger().debug(
            'Failed to retrieve manpage for command "{}". Reason: {}'.format(
                command, str(e)
            )
        )
        return "No manpage available."


def get_file_info(words):
    """
    If the user is mentioning a file, return the filename and its file
    contents.
    """
    for word in words.split():
        filename = word.rstrip(",.!").strip("\"'")
        if not match(r"[A-Za-z0-9_\-]+\.[a-z]+", filename.split("/")[-1]):
            continue
        if not isfile(filename):
            continue
        if not access(filename, R_OK):
            continue
        if is_binary(filename):
            continue
        with open(filename, "r") as file:
            get_logger().debug("Loading file: " + filename)
            return filename, file.read(3072)
    return None, None


def get_commandline_history(commandline, cursor_position):
    history_size = int(get_config("history_size") or 0)
    if history_size == 0:
        get_logger().debug("Commandline history disabled.")
        return "No commandline history available."

    def yield_history():
        command = commandline.split(" ")[0]
        before_cursor = commandline[:cursor_position]
        after_cursor = commandline[cursor_position:]

        proc = Popen(
            ["fish", "-c", 'history search --prefix "{}"'.format(command)],
            stdout=PIPE,
            stderr=DEVNULL,
        )
        assert proc.stdout is not None
        while True:
            line = proc.stdout.readline()
            if not line:
                break
            item = line.decode("utf-8").strip()
            if item.startswith(before_cursor) and item.endswith(after_cursor):
                yield item

    history = list(islice(yield_history(), history_size))

    if len(history) == 0:
        return "No commandline history available."
    return "\n".join(history)


def get_system_prompt():
    return {
        "role": "system",
        "content": textwrap.dedent("""\
        You are a shell scripting assistant working inside a fish shell.
        The operating system is {os}. Your output must to be shell runnable.
        You may consult Stack Overflow and the official Fish shell
        documentation for answers.
        """).format(os=get_os()),
    }


def get_messages(instructions):
    instructions[0]["content"] = (
        get_system_prompt()["content"] + "\n\n" + instructions[0]["content"]
    )
    return instructions


def get_custom_headers():
    """
    Parse custom headers from config.

    The headers config option should be in the format:
    headers = Header-Name: value, Another-Header: value

    This is useful for authentication headers like Cloudflare Access.
    """
    headers_config = get_config("headers")
    if not headers_config:
        return None

    headers = {}
    for header in headers_config.split(","):
        header = header.strip()
        if ":" in header:
            key, value = header.split(":", 1)
            headers[key.strip()] = value.strip()
    return headers if headers else None


def get_bedrock_client():
    """
    Create a boto3 Bedrock Runtime client using the standard AWS credential
    chain. Supports named profiles via the aws_profile config option.
    """
    import boto3

    aws_region = get_config("aws_region") or "us-east-1"
    aws_profile = get_config("aws_profile")
    if aws_profile:
        session = boto3.Session(
            profile_name=aws_profile,
            region_name=aws_region,
        )
    else:
        session = boto3.Session(region_name=aws_region)
    return session.client("bedrock-runtime")


def get_messages_for_bedrock(messages):
    """
    Convert OpenAI-format messages to the Bedrock Converse API format.
    System messages are extracted separately since the Converse API
    accepts them as a top-level parameter.
    """
    system_prompts = []
    converse_messages = []
    for message in messages:
        if message.get("role") == "system":
            system_prompts.append({"text": message.get("content")})
        else:
            converse_messages.append(
                {
                    "role": message.get("role"),
                    "content": [{"text": message.get("content")}],
                }
            )
    return system_prompts, converse_messages


def get_openai_client():
    custom_headers = get_custom_headers()

    if get_config("provider") == "azure":
        from openai import AzureOpenAI

        server = get_config("server")
        if not server:
            raise Exception('Azure provider requires "server" configuration.')

        return AzureOpenAI(
            azure_endpoint=server,
            api_version="2023-07-01-preview",
            api_key=get_config("api_key"),
            azure_deployment=get_config("azure_deployment"),
            default_headers=custom_headers,
        )
    elif get_config("provider") == "self-hosted":
        from openai import OpenAI

        return OpenAI(
            base_url=get_config("server"),
            api_key=get_config("api_key") or "dummy",
            default_headers=custom_headers,
        )
    elif get_config("provider") == "openai":
        from openai import OpenAI

        return OpenAI(
            api_key=get_config("api_key"),
            organization=get_config("organization"),
            default_headers=custom_headers,
        )
    elif get_config("provider") == "deepseek":
        # DeepSeek is compatible with OpenAI Python SDK
        from openai import OpenAI

        return OpenAI(
            api_key=get_config("api_key"),
            base_url="https://api.deepseek.com",
            default_headers=custom_headers,
        )
    elif get_config("provider") == "bedrock":
        from openai import OpenAI

        aws_region = get_config("aws_region") or "us-east-1"
        api_key = get_config("api_key")
        if not api_key:
            aws_profile = get_config("aws_profile")
            if aws_profile:
                from aws_bedrock_token_generator import BedrockTokenGenerator
                from botocore.session import Session as BotocoreSession

                session = BotocoreSession(profile=aws_profile)
                credentials = session.get_credentials()
                if credentials is None:
                    raise RuntimeError(
                        'No AWS credentials found for profile "{}".'.format(
                            aws_profile
                        )
                    )
                api_key = BedrockTokenGenerator().get_token(
                    credentials=credentials,
                    region=aws_region,
                )
            else:
                from aws_bedrock_token_generator import provide_token

                api_key = provide_token(region=aws_region)
        return OpenAI(
            base_url="https://bedrock-mantle.{}.api.aws/v1".format(aws_region),
            api_key=api_key,
            default_headers=custom_headers,
        )
    elif get_config("provider") == "groq":
        from groq import Groq

        return Groq(
            api_key=get_config("api_key"),
            default_headers=custom_headers,
        )
    elif get_config("provider") == "cohere":
        # https://docs.cohere.com/docs/compatibility-api
        from openai import OpenAI

        return OpenAI(
            api_key=get_config("api_key"),
            base_url="https://api.cohere.ai/compatibility/v1",
            default_headers=custom_headers,
        )
    elif get_config("provider") == "orcarouter":
        from openai import OpenAI

        return OpenAI(
            api_key=get_config("api_key"),
            base_url="https://api.orcarouter.ai/v1",
            default_headers=custom_headers,
        )
    elif get_config("provider") == "atlascloud":
        from openai import OpenAI

        return OpenAI(
            api_key=get_config("api_key"),
            base_url="https://api.atlascloud.ai/v1",
            default_headers=custom_headers,
        )
    elif get_config("provider") == "cheaperinference":
        from openai import OpenAI

        return OpenAI(
            api_key=get_config("api_key"),
            base_url="https://api.cheaperinference.com/v1",
            default_headers=custom_headers,
        )
    elif get_config("provider") == "cloudgpu":
        from openai import OpenAI

        return OpenAI(
            api_key=get_config("api_key"),
            base_url="https://cloudgpu.app/v1",
            default_headers=custom_headers,
        )
    elif get_config("provider") == "runcrate":
        from openai import OpenAI

        return OpenAI(
            api_key=get_config("api_key"),
            base_url="https://api.runcrate.ai/v1",
            default_headers=custom_headers,
        )
    elif get_config("provider") == "nodecode":
        from openai import OpenAI

        return OpenAI(
            api_key=get_config("api_key") or environ.get("NODECODE_API_KEY"),
            base_url="https://api.nodecode.ai/v1",
            default_headers=custom_headers,
        )
    elif get_config("provider") == "droprouter":
        from openai import OpenAI

        return OpenAI(
            api_key=get_config("api_key") or environ.get("DROPROUTER_API_KEY"),
            base_url="https://droprouter.com/v1",
            default_headers=custom_headers,
        )
    else:
        raise Exception('Unknown provider "{}".'.format(get_config("provider")))


def get_messages_for_anthropic(messages):
    user_messages = []
    system_messages = []
    for message in messages:
        if message.get("role") == "system":
            system_messages.append(message.get("content"))
        else:
            user_messages.append(message)
    return system_messages, user_messages


def get_messages_for_gemini(messages):
    """
    Create message history which can be used with Gemini.
    Google uses a different chat history format than OpenAI.
    The message content should be put in a parts array and
    system messages are not supported.
    """
    outputs = []
    system_messages = []
    other_messages = []
    for message in messages:
        if message.get("role") == "system":
            system_messages.append({"text": message.get("content")})
        else:
            other_messages.append(message)

    for i in range(len(other_messages)):
        message = other_messages[i]
        if message.get("role") == "user":
            outputs.append(
                {
                    "role": "user",
                    "parts": system_messages
                    + [{"text": message.get("content")}]
                    if i == 0
                    else [{"text": message.get("content")}],
                }
            )
        elif message.get("role") == "assistant":
            outputs.append(
                {"role": "model", "parts": [{"text": message.get("content")}]}
            )
    return outputs


def create_system_prompt(messages):
    return "\n\n".join(
        list(
            map(
                lambda message: message.get("content"),
                list(
                    filter(
                        lambda message: message.get("role") == "system",
                        messages,
                    )
                ),
            )
        )
    )


def get_response(messages):
    if get_config("redact") != "False":
        messages = redact(messages)

    start_time = time_ns()

    custom_headers = get_custom_headers()

    if get_config("provider") == "anthropic":
        if get_config("use_subscription") == "True":
            # Use the subscription through the Claude CLI
            try:
                import subprocess
                import sys

                # Run without tools or project settings, and in safe mode, so
                # that a repository's .claude/ and .mcp.json can't add hooks,
                # MCP servers, plugins, helper commands or CLAUDE.md wherever
                # the shell happens to be. Safe mode is set through the
                # environment so that Claude Code before 2.1.169, which
                # ignores it, still works.
                args = [
                    "claude",
                    "-p",
                    str(messages),
                    "--tools",
                    "",
                    "--setting-sources",
                    "user",
                ]
                model = get_config("model")
                if model:
                    args += ["--model", model]
                result = subprocess.run(
                    args,
                    capture_output=True,
                    text=True,
                    check=True,
                    env={**environ, "CLAUDE_CODE_SAFE_MODE": "1"},
                )
                return result.stdout
            except FileNotFoundError:
                print(
                    "Error: The 'claude' CLI command was not found in your PATH.",
                    file=sys.stderr,
                )
                sys.exit(1)
            except subprocess.CalledProcessError as e:
                print(
                    f"Error running Claude CLI (exit code {e.returncode}):\n{e.stderr}",
                    file=sys.stderr,
                )
                sys.exit(e.returncode)
        else:
            from anthropic import Anthropic

            client = Anthropic(
                api_key=get_config("api_key"),
                default_headers=custom_headers,
            )
            system_messages, user_messages = get_messages_for_anthropic(
                messages
            )
            params = {
                "model": get_config("model") or "claude-haiku-4-5-20251001",
                "system": "\n".join(system_messages),
                "messages": user_messages,
                "max_tokens": 4096,
            }
            if extra_body := get_config("extra_body"):
                import json

                params["extra_body"] = json.loads(extra_body)
            completions = client.messages.create(**params)
            # Models with thinking enabled return one or more thinking blocks
            # before the text block(s) holding the actual answer.
            response = "".join(
                block.text
                for block in completions.content
                if block.type == "text"
            )
    elif get_config("provider") == "opencode":
        import json
        import subprocess
        import sys

        try:
            result = subprocess.run(
                ["opencode", "run", "--format", "json", str(messages)],
                capture_output=True,
                text=True,
            )
        except FileNotFoundError:
            print(
                "Error: The 'opencode' CLI command was not found in your PATH.",
                file=sys.stderr,
            )
            sys.exit(1)
        if result.returncode != 0:
            print(
                f"Error running OpenCode CLI (exit code {result.returncode}):\n"
                f"{result.stdout}",
                file=sys.stderr,
            )
            sys.exit(result.returncode)
        texts = []
        for line in result.stdout.splitlines():
            if not line.strip():
                continue
            event = json.loads(line)
            if event.get("type") == "text":
                texts.append(event.get("part", {}).get("text", ""))
        response = "\n".join(texts)
    elif get_config("provider") == "groq":
        default_groq_model = "qwen/qwen3-32b"
        groq_qwen_reasoning_models = ["qwen/qwen3-32b", "qwen-qwq-32b"]
        model = get_config("model") or default_groq_model
        params = {
            "model": model,
            "messages": messages,
            "stream": False,
            "max_completion_tokens": 4096,
            "top_p": 0.95,
            "n": 1,
        }
        # This removes the thinking tokens for the qwen-qwq-32b model:
        if model in groq_qwen_reasoning_models:
            params["reasoning_format"] = "parsed"
        completions = get_openai_client().chat.completions.create(**params)
        response = completions.choices[0].message.content
    elif get_config("provider") == "google":
        from typing import Any

        from google import genai
        from google.genai import types
        from google.genai.types import ThinkingConfig, ThinkingLevel

        google_kwargs: dict[str, Any] = {
            "api_key": get_config("api_key"),
        }
        if custom_headers:
            from google.genai.types import HttpOptions

            google_kwargs["http_options"] = HttpOptions(headers=custom_headers)
        client = genai.Client(**google_kwargs)
        model = get_config("model") or "gemini-3.1-pro-preview"
        thinking_config: ThinkingConfig | None = None
        if "gemini-2.5" in model:
            # Gemini 2.5 uses thinking_budget (512 to 32768 tokens)
            # Note: gemini-2.5-flash-lite supports 512 to 24576 tokens
            thinking_config = ThinkingConfig(thinking_budget=1024)
        elif "gemini-3" in model:
            # Gemini 3 uses thinking_level (one of
            # ['minimal', 'low', 'medium', 'high'])
            thinking_config = ThinkingConfig(
                thinking_level=ThinkingLevel("low")
            )
        else:
            get_logger().debug(
                (
                    f"Unknown model '{model}'. Making API call without a "
                    "thinking config. If this is unexpected, file a feature "
                    "request at https://github.com/Realiserad/fish-ai/issues"
                )
            )
        response = client.models.generate_content(
            model=model,
            contents=get_messages_for_gemini(messages),
            config=types.GenerateContentConfig(thinking_config=thinking_config),
        ).text
    elif get_config("provider") == "bedrock":
        bedrock_api = get_config("bedrock_api") or "mantle"
        if bedrock_api == "converse":
            client = get_bedrock_client()
            model = (
                get_config("model")
                or "us.anthropic.claude-haiku-4-5-20251001-v1:0"
            )
            system_prompts, converse_messages = get_messages_for_bedrock(
                messages
            )
            params = {
                "modelId": model,
                "messages": converse_messages,
            }
            if system_prompts:
                params["system"] = system_prompts
            converse_response = client.converse(**params)
            response = converse_response["output"]["message"]["content"][0][
                "text"
            ]
        elif bedrock_api == "mantle":
            params = {
                "model": get_config("model")
                or "anthropic.claude-haiku-4-5-20251001-v1:0",
                "messages": messages,
                "stream": False,
                "n": 1,
            }
            if extra_body := get_config("extra_body"):
                import json

                params["extra_body"] = json.loads(extra_body)
            completions = get_openai_client().chat.completions.create(**params)
            response = completions.choices[0].message.content
        else:
            raise Exception(
                'Unknown bedrock_api "{}". Use "converse" or "mantle".'.format(
                    bedrock_api
                )
            )
    elif get_config("provider") == "orcarouter":
        params = {
            "model": get_config("model") or "orcarouter/auto",
            "messages": messages,
            "stream": False,
        }

        if extra_body := get_config("extra_body"):
            import json

            params["extra_body"] = json.loads(extra_body)
        else:
            params["extra_body"] = {
                "reasoning": {"effort": "minimal", "exclude": True}
            }

        completions = get_openai_client().chat.completions.create(**params)
        response = completions.choices[0].message.content
    elif get_config("provider") == "atlascloud":
        params = {
            "model": get_config("model") or "deepseek-ai/deepseek-v4-flash",
            "messages": messages,
            "stream": False,
        }
        if extra_body := get_config("extra_body"):
            import json

            params["extra_body"] = json.loads(extra_body)
        completions = get_openai_client().chat.completions.create(**params)
        response = completions.choices[0].message.content
    elif get_config("provider") == "cheaperinference":
        params = {
            "model": get_config("model") or "gpt-5.4-mini",
            "messages": messages,
            "stream": False,
        }
        if extra_body := get_config("extra_body"):
            import json

            params["extra_body"] = json.loads(extra_body)
        completions = get_openai_client().chat.completions.create(**params)
        response = completions.choices[0].message.content
    elif get_config("provider") == "cloudgpu":
        params = {
            "model": get_config("model") or "deepseek-v4-flash",
            "messages": messages,
            "stream": False,
        }
        if extra_body := get_config("extra_body"):
            import json

            params["extra_body"] = json.loads(extra_body)
        completions = get_openai_client().chat.completions.create(**params)
        response = completions.choices[0].message.content
    elif get_config("provider") == "runcrate":
        params = {
            "model": get_config("model") or "deepseek-ai/DeepSeek-V4.1-Flash",
            "messages": messages,
            "stream": False,
        }
        if extra_body := get_config("extra_body"):
            import json

            params["extra_body"] = json.loads(extra_body)
        completions = get_openai_client().chat.completions.create(**params)
        response = completions.choices[0].message.content
    elif get_config("provider") == "nodecode":
        params = {
            "model": get_config("model") or "nodecode-cyber-v1",
            "messages": messages,
            "stream": False,
        }
        if extra_body := get_config("extra_body"):
            import json

            params["extra_body"] = json.loads(extra_body)
        completions = get_openai_client().chat.completions.create(**params)
        response = completions.choices[0].message.content
    elif get_config("provider") == "droprouter":
        params = {
            "model": get_config("model") or "deepseek-v4.1-flash",
            "messages": messages,
            "stream": False,
        }
        if extra_body := get_config("extra_body"):
            import json

            params["extra_body"] = json.loads(extra_body)
        completions = get_openai_client().chat.completions.create(**params)
        response = completions.choices[0].message.content
    else:
        params = {
            "model": get_config("model") or "gpt-4o",
            "messages": messages,
            "stream": False,
        }
        if extra_body := get_config("extra_body"):
            import json

            params["extra_body"] = json.loads(extra_body)
        completions = get_openai_client().chat.completions.create(**params)
        response = completions.choices[0].message.content

    end_time = time_ns()
    get_logger().debug("Response received from backend: " + repr(response))
    get_logger().debug(
        "Processing time: "
        + str(round((end_time - start_time) / 1000000))
        + " ms."
    )
    return remove_thinking_tokens(response)


def remove_thinking_tokens(response):
    """
    Removes thinking tokens which may be present in the beginning of the
    response.

    Example with thinking tokens:

      <think>bar</think>foo -> foo

    :param response: The response from the backend.
    :return: The output without any thinking tokens.
    """
    if not response.strip().startswith("<think>"):
        return response.strip()

    import re

    match = re.search(r"<think>(.*?)</think>(.*)", response, re.DOTALL)
    if match:
        return match.group(2).strip()
    else:
        return response.strip()


def get_install_dir():
    if "XDG_DATA_HOME" in environ:
        return expandvars("$XDG_DATA_HOME/fish-ai")
    else:
        return expanduser("~/.local/share/fish-ai")
