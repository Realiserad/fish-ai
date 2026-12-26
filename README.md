![Badge with time spent](https://img.shields.io/endpoint?url=https%3A%2F%2Fgist.githubusercontent.com%2FRealiserad%2Fd3ec7fdeecc35aeeb315b4efba493326%2Fraw%2Ffish-ai-git-estimate.json)
![Popularity badge](https://img.shields.io/endpoint?url=https%3A%2F%2Fgist.githubusercontent.com%2FRealiserad%2Fd3ec7fdeecc35aeeb315b4efba493326%2Fraw%2Fpopularity.json)
[![Donate XMR](https://img.shields.io/badge/Donate_XMR-grey?style=for-the-badge&logo=monero)](https://github.com/user-attachments/assets/07a2947f-6e5a-480f-990a-77204933411f)

Read in [Português 🇧🇷](README-PT.md) or [English 🇺🇸](README.md).

# About

`fish-ai` adds AI functionality to [Fish](https://fishshell.com).
It's awesome! I built it to make my life easier, and I hope it will make
yours easier too. Here is the complete sales pitch:

- It can turn a comment into a shell command and vice versa, which means
less time spent
reading manpages, googling and copy-pasting from Stack Overflow. Great
when working with `git`, `kubectl`, `curl` and other tools with loads
of parameters and switches.
- Did you make a typo? It can also fix a broken command (similarly to
[`thefuck`](https://github.com/nvbn/thefuck)).
- Not sure what to type next or just lazy? Let the language model autocomplete
your commands with a built in fuzzy finder.
- Everything is done using two (configurable) keyboard shortcuts, no mouse needed!
- It can be hooked up to the language model of your choice (even a self-hosted one!).
- The whole thing is open source, hopefully somewhat easy to read and
around 2000 lines of code, which means that you can audit the code
yourself in an afternoon.
- Install and update with ease using [`fisher`](https://github.com/jorgebucaran/fisher).
- Tested on both macOS and the most common Linux distributions.
- Does not interfere with [`fzf.fish`](https://github.com/PatrickF1/fzf.fish),
[`tide`](https://github.com/IlanCosman/tide) or any of the other plugins
you're already using!
- Does not wrap your shell, install telemetry or force you to switch
to a proprietary terminal emulator.

This plugin was originally based on [Tom Dörr's `fish.codex` repository](https://github.com/tom-doerr/codex.fish).
Without Tom, this repository would not exist!

If you like it, please add a ⭐.

Bug fixes are welcome! I consider this project largely feature complete.
Before opening a PR for a feature request, consider opening an issue where
you explain what you want to add and why, and we can talk about it first.

## 🎥 Demo

![Demo](https://github.com/user-attachments/assets/86b61223-e568-4152-9e5e-d572b2b1385b)

## 👨‍🔧 How to install

### Install `fish-ai`

Make sure `git` and either [`uv`](https://github.com/astral-sh/uv), or
[a supported version of Python](https://github.com/Realiserad/fish-ai/blob/main/.github/workflows/python-tests.yaml)
along with `pip` and `venv` is installed. Then grab the plugin using
[`fisher`](https://github.com/jorgebucaran/fisher):

```shell
fisher install realiserad/fish-ai
```

### Create a configuration

Create a configuration file `$XDG_CONFIG_HOME/fish-ai.ini` (use
`~/.config/fish-ai.ini` if `$XDG_CONFIG_HOME` is not set) where
you specify which language modelM `fish-ai` should talk to.

#### Anthropic

To use [Anthropic](https://www.anthropic.com)
with an API key:

```ini
[anthropic]
provider = anthropic
api_key = <your API key>
; Claude models decides on its own when to think. To make them respond
; faster, thinking can be turned off by uncommenting the line below:
;extra_body = {"thinking": {"type": "disabled"}}
```

To use [Anthropic](https://www.anthropic.com) with a
subscription (requires the [Claude Code CLI](https://code.claude.com/docs/en/quickstart)
to be installed):

```ini
[anthropic]
provider = anthropic
use_subscription = True
```

Claude Code is executed with guardrails, see [PR #914 for details](https://github.com/Realiserad/fish-ai/pull/914/changes).

#### Atlas Cloud

To use [Atlas Cloud](https://www.atlascloud.ai):

```ini
[atlascloud]
provider = atlascloud
api_key = <your API key>
model = deepseek-ai/deepseek-v4-flash
```

You can create an API key [here](https://console.atlascloud.ai/api-keys).

#### Azure OpenAI

To use [Azure OpenAI](https://azure.microsoft.com/en-us/products/ai-services/openai-service):

```ini
[fish-ai]
configuration = azure

[azure]
provider = azure
server = https://<your instance>.openai.azure.com
model = <your deployment name>
api_key = <your API key>
```

#### Bedrock

[AWS Bedrock](https://aws.amazon.com/bedrock) provides language models hosted
by AWS. They can be accessed either through the Mantle gateway or the
Converse API.

If no `api_key` is configured, a short-term token is automatically
generated from your
[AWS credentials](https://docs.aws.amazon.com/cli/latest/userguide/cli-chap-authentication.html).
You can also specify an `api_key` directly if you prefer to use a
[Bedrock API key](https://docs.aws.amazon.com/bedrock/latest/userguide/api-keys.html).

Use `aws_profile` to select a named profile from your AWS configuration. If omitted,
the default credential chain is used.

Available model IDs are listed in the [Bedrock documentation](https://docs.aws.amazon.com/bedrock/latest/userguide/model-cards.html).

##### Converse API

To use the [Converse API](https://docs.aws.amazon.com/bedrock/latest/userguide/converse-api.html):

```ini
[fish-ai]
configuration = aws-converse

[aws-converse]
provider = bedrock
bedrock_api = converse
model = anthropic.claude-haiku-4-5-20251001-v1:0
aws_region = us-east-1
aws_profile = default
```

It requires the `bedrock:InvokeModel` permission.

##### Mantle gateway

To use the [Mantle gateway](https://docs.aws.amazon.com/bedrock/latest/userguide/bedrock-mantle.html):

```ini
[fish-ai]
configuration = aws-mantle

[aws-mantle]
provider = bedrock
model = anthropic.claude-haiku-4-5
aws_region = us-east-1
aws_profile = default
```

It requires the `bedrock-mantle:CreateInference` permission.

#### Cheaper Inference

To use [Cheaper Inference](https://cheaperinference.com):

```ini
[cheaperinference]
provider = cheaperinference
api_key = <your API key>
model = gpt-5.4-mini
```

You can create an API key [here](https://cheaperinference.com/signup).

#### CloudGPU

To use [CloudGPU](https://cloudgpu.app):

```ini
[cloudgpu]
provider = cloudgpu
api_key = <your API key>
model = deepseek-v4-flash
```

`GET https://cloudgpu.app/v1/models` lists the available model IDs.

#### Cohere

To use [Cohere](https://cohere.com):

```ini
[cohere]
provider = cohere
api_key = <your API key>
model = command-a-03-2025
```

#### DeepSeek

To use [DeepSeek](https://www.deepseek.com):

```ini
[deepseek]
provider = deepseek
api_key = <your API key>
model = deepseek-chat
```

You can create a personal access token (PAT) [here](https://github.com/settings/tokens).
The PAT does not require any permissions.

#### DropRouter

To use [DropRouter](https://droprouter.com), a prepaid API for models from
several labs:

```ini
[droprouter]
provider = droprouter
api_key = <your API key>
model = deepseek-v4.1-flash
```

`GET https://droprouter.com/v1/models` lists the available model IDs. If
`api_key` is omitted, `DROPROUTER_API_KEY` is read from the environment.
DropRouter passes each request to a third-party supplier that runs the model.

#### Google

To use [Gemini](https://ai.google.com) from Google:

```ini
[google]
provider = google
api_key = <your API key>
model = gemini-3.1-pro-preview
```

#### Groq

To use [Groq](https://groq.com):

```ini
[groq]
provider = groq
api_key = <your API key>
```

#### Nodecode

To use [Nodecode](https://nodecode.ai/docs/cyber):

```ini
[nodecode]
provider = nodecode
api_key = <your API key>
model = nodecode-cyber-v1
```

You can create an API key [here](https://nodecode.ai/account/keys). If
`api_key` is omitted, `NODECODE_API_KEY` is read from the environment.

#### OpenAI

To use [OpenAI](https://platform.openai.com):

```ini
[fish-ai]
configuration = openai

[openai]
provider = openai
model = gpt-4o
api_key = <your API key>
organization = <your organization>
```

#### OpenCode

To use [OpenCode](https://opencode.ai) (requires the
[OpenCode CLI](https://opencode.ai/docs) to be installed):

```ini
[opencode]
provider = opencode
```

OpenCode is currently running without additional guardrails.

#### OpenRouter

To use [OpenRouter](https://openrouter.ai):

```ini
[fish-ai]
configuration = openrouter

[openrouter]
provider = self-hosted
server = https://openrouter.ai/api/v1
model = google/gemini-3-flash-preview
api_key = <your API key>
extra_body = {"reasoning": {"effort": "minimal", "exclude": true}}
```

#### OrcaRouter

To use [OrcaRouter](https://www.orcarouter.ai):

```ini
[fish-ai]
configuration = orcarouter

[orcarouter]
provider = orcarouter
api_key = <your API key>
```

#### Runcrate

To use [Runcrate](https://runcrate.ai):

```ini
[runcrate]
provider = runcrate
api_key = <your API key>
model = deepseek-ai/DeepSeek-V4.1-Flash
```

You can create an API key [here](https://runcrate.ai/dashboard/api-keys).

#### Self-hosted

To use a self-hosted language model (behind an OpenAI-compatible API):

```ini
[fish-ai]
configuration = self-hosted

[self-hosted]
provider = self-hosted
server = https://<your server>:<port>/v1
model = <your model>
api_key = <your API key>
```

If you are self-hosting, my recommendation is to use
[Ollama](https://github.com/ollama/ollama) with
[Llama 3.3 70B](https://ollama.com/library/llama3.3). An out of the box
configuration  running on `localhost` could then look something
like this:

```ini
[fish-ai]
configuration = local-llama

[local-llama]
provider = self-hosted
model = llama3.3
server = http://localhost:11434/v1
```

### Put the API key on your keyring

Instead of putting the API key in the configuration file, you can let
`fish-ai` load it from your keyring. To save a new API key or transfer
an existing API key to your keyring, run `fish_ai_put_api_key`.

## 🙉 How to use

### Transform comments into commands and vice versa

Type a comment (anything starting with `#`), and press **Ctrl + P** to turn it
into shell command! Note that if your comment is very brief or vague, the language
model may decide to improve the comment instead of providing a shell command. You
then need to press **Ctrl + P** again.

You can also run it in reverse. Type a command and press **Ctrl + P** to turn it
into a comment explaining what the command does.

### Autocomplete commands

Begin typing your command or comment and press **Ctrl + Space** to display a list
of completions in [`fzf`](https://github.com/junegunn/fzf) (it is bundled
with the plugin, no need to install it separately).

To refine the results, type some instructions and press **Ctrl + P**
inside `fzf`.

### Suggest fixes

If a command fails, you can immediately press **Ctrl + Space** at the command prompt
to let `fish-ai` suggest a fix!

## 🤸 Additional options

You can tweak the behaviour of `fish-ai` by putting additional options in your
`fish-ai.ini` configuration file.

### Change the default key bindings

By default, `fish-ai` binds to **Ctrl + P** and **Ctrl + Space**. You
may want to change this if there is interference with any existing key
bindings on your system.

To change the key bindings, set `keymap_1` (defaults to **Ctrl + P**)
and `keymap_2` (defaults to **Ctrl + Space**) to the key binding escape
sequence of the key binding you want to use.

To get the correct key binding escape sequence, use
[`fish_key_reader`](https://fishshell.com/docs/current/cmds/fish_key_reader.html).

For example, if you have the following output from `fish_key_reader`:

```shell
$ fish_key_reader
Press a key:
bind ctrl-p 'do something'
$ fish_key_reader
Press a key:
bind ctrl-space 'do something'
```

Then put the following in your configuration file:

```ini
[fish-ai]
keymap_1 = 'ctrl-p'
keymap_2 = 'ctrl-space'
```

Restart the shell for the changes to take effect.

### Explain in a different language

To explain shell commands in a different language, set the `language` option
to the name of the language. For example:

```ini
[fish-ai]
language = Swedish
```

This will only work well if the language model you are using has been trained
on a dataset with the chosen language.

### Number of completions

To change the number of completions suggested by the language model when
pressing **Ctrl + Space**, set the `completions` option. The default value
is `5`.

Here is an example of how you can increase the number of completions to `10`:

```ini
[fish-ai]
completions = 10
```

To change the number of refined completions suggested by the language model
when pressing **Ctrl + P** in `fzf`, set the `refined_completions` option.
The default value is `3`.

```ini
[fish-ai]
refined_completions = 5
```

### Personalise completions using commandline history

You can personalise completions suggested by the language model by sending
an excerpt of your commandline history.

To enable it, specify the maximum number of commands from the history
to send to the language model using the `history_size` option. The default
value is `0` (do not send any commandline history).

```ini
[fish-ai]
history_size = 5
```

If you enable this option, consider the use of [`sponge`](https://github.com/meaningful-ooo/sponge)
to automatically remove broken commands from your commandline history.

### Preview pipes

To send the output of a pipe to the language model when completing a command,
use the `preview_pipe` option.

```ini
[fish-ai]
preview_pipe = True
```

This will send the output of the longest consecutive pipe after the last
unterminated parenthesis before the cursor. For example, if you autocomplete
`az vm list | jq`, the output from `az vm list` will be sent to the language
model.

This behaviour is disabled by default, as it may slow down the completion
process and lead to commands being executed twice.

### Configure the progress indicator

You can change the progress indicator (the default is ⏳) shown when the
plugin is waiting for a response from the language model.

To change the default, set the `progress_indicator` option to zero or
more characters.

```ini
[fish-ai]
progress_indicator = wait...
```

### Use custom headers

You can send custom HTTP headers using the `headers` option. Specify one
or more headers using comma-separated `Key: Value` pairs. For example:

```ini
[fish-ai]
headers = Header-1: value1, Header-2: value2
```

## 🎭 Switch between contexts

You can switch between different sections in the configuration using the
`fish_ai_switch_context` command.

## 🐾 Data privacy

When using the plugin, `fish-ai` submits the name of your OS and the
commandline buffer to the language model.

When you codify or complete a command, it also sends the contents of any
files you mention (as long as the file is readable), and when you explain
or complete a command, the output from `<command> --help` is provided to
the language model for reference.

`fish-ai` can also send an excerpt of your commandline history
when completing a command. This is disabled by default.

Finally, to fix the previous command, the previous commandline buffer,
along with any terminal output and the corresponding exit code is sent
to the language model.

If you are concerned with data privacy, you should use a self-hosted
language model. When hosted locally, no data ever leaves your machine.

Note that when `fish-ai` is calling a CLI tool (such as Claude Code), the
CLI tool may send additional data or run commands.

### Redaction of sensitive information

The plugin attempts to redact sensitive information from the prompt
before submitting it to the language model. Sensitive information is
replaced by the `<REDACTED>` placeholder.

The following information is redacted:

- Passwords and API keys supplied as commandline arguments
- PEM-encoded private keys stored in files
- Bearer tokens, provided to e.g. cURL

If you trust the language model provider (e.g. because you are hosting
locally) you can disable redaction using the `redact = False` option.
