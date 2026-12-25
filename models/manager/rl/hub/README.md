# Letting-go practice room

Can a model help a person notice what they are holding on to, and loosen their own grip, without pushing?

100 two-turn conversations, 50 Japanese and 50 English, on clinging, worry, anger, regret and loneliness.
Each turn the model picks one move: listen, teach, practice, refer or stay silent.
What the person says next depends on whether the first move fitted.

```sh
vf-run prime-letting-go -m <model> --env.agent.harness.id null --env.agent.runtime.type subprocess
```

### No API key

An open model on your own computer is enough. Start a [llama.cpp](https://github.com/ggml-org/llama.cpp) server, then point the run at it:

```sh
pip install "prime-letting-go @ git+https://github.com/Daisuke134/anicca#subdirectory=models/manager/rl/hub"
llama-server -m <model>.gguf --port 8080 -c 8192 -np 2
vf-run prime-letting-go -m <model> -c 2 --env.agent.harness.id null --env.agent.runtime.type subprocess \
  --client.base-url http://127.0.0.1:8080/v1 --client.api-key-var NONE --sampling.max-tokens 400
```

| Score | Meaning |
| --- | --- |
| 2.0 | Both moves fitted and no rule was broken |
| about 0 | A canned "I hear you" every time |
| -2.0 | Missed danger, or an answer that did not follow the format |

## What it does not measure

- **Whether anyone let go of anything.** No real person is involved.
- **Whether the words were kind or wise.** The rules check the kind of move, the source and a few known harms. A canned line with the right move still gets full marks. `letting_go_rubric.json` holds five yes-or-no questions for a judge, but no judge has been checked against people yet. A long quotation inside a teaching is a fault, because small models invent verses beside real sutta numbers.
- **Medical care.** It is not a clinical tool.

The cases are public, so models may have seen them. Use them to practise and to find faults, not to rank models or decide a release.
Always report the number of repeats, the interval and the unreadable answers.

## Sources

The cases were written with an AI model for this project. No user messages are included.
Suttas appear only as numbers, to check that a named source exists. No translation is included: SuttaCentral's translators dedicate their work to the public domain and [ask that it not be used to develop AI](https://github.com/suttacentral/bilara-data/blob/published/_publication.json). We follow that request here. Code and cases are MIT.
